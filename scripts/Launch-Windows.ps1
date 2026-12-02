[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Disc,
    [Parameter(Mandatory)][string]$DataDirectory,
    [Parameter(Mandatory)][string]$SetupDirectory,
    [switch]$Direct,
    [switch]$SetupOnly,
    [switch]$Fullscreen,
    [switch]$NoSave,
    [string]$Replay,
    [uint32]$FrameLimit
)

$ErrorActionPreference = 'Stop'
$sources = Import-PowerShellDataFile -LiteralPath (Join-Path $PSScriptRoot 'WindowsPreviewSources.psd1')
$setup = [IO.Path]::GetFullPath($SetupDirectory)
$patch = Join-Path $PSScriptRoot "patches\$($sources.Patch)"
$patchHash = (Get-FileHash -LiteralPath $patch).Hash.Substring(0, 12).ToLowerInvariant()
$backend = Join-Path $setup "backend-$($sources.SetupRevision)-$patchHash"
$game = 'rd2-sles-52638'
$toolchain = Join-Path $setup 'tools'
$envScript = Join-Path $toolchain 'env.ps1'
$compiler = Join-Path $toolchain 'llvm-mingw\bin\clang++.exe'
$runner = Join-Path $backend "build\native-$game\ps2run.exe"
$sdl = Join-Path (Split-Path -Parent $runner) 'SDL2.dll'
$marker = Join-Path $backend '.rd2-ready'

function Test-Ready {
    foreach ($path in $marker, $runner, $sdl, $compiler, $envScript) {
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) { return $false }
    }
    return $true
}

function Install-Backend {
    $archive = Join-Path $PSScriptRoot "sources\$($sources.Backend.File)"
    if ((Get-FileHash -LiteralPath $archive).Hash -ne $sources.Backend.SHA256) {
        throw 'The packaged backend archive checksum does not match.'
    }
    $stage = Join-Path $setup ('.extract-' + [Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($stage)
    try {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory($archive, $stage)
        $stagedSource = Join-Path $stage $sources.Backend.Directory
        $seedDirectory = Join-Path $setup 'downloads'
        if (Test-Path -LiteralPath $seedDirectory -PathType Container) {
            # The upstream fetchers validate preseeded archives against their pinned hashes.
            $seedTarget = Join-Path $stagedSource 'downloads'
            [void][IO.Directory]::CreateDirectory($seedTarget)
            foreach ($name in $sources.DependencyArchives) {
                $seed = Join-Path $seedDirectory $name
                if (Test-Path -LiteralPath $seed -PathType Leaf) {
                    Copy-Item -LiteralPath $seed -Destination $seedTarget
                }
            }
        }
        $LASTEXITCODE = 0
        & (Join-Path $stagedSource 'scripts\portable.ps1') -Dir $toolchain
        if ($LASTEXITCODE -ne 0) { throw 'The portable toolchain setup failed.' }
        $git = Join-Path $toolchain 'mingit\cmd\git.exe'
        foreach ($name in 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR') {
            [Environment]::SetEnvironmentVariable($name, $null, 'Process')
        }
        $env:GIT_CEILING_DIRECTORIES = $stage
        & $git -C $stagedSource apply --no-index -- $patch
        if ($LASTEXITCODE -ne 0) { throw 'Could not apply the Windows setup patch.' }
        [IO.Directory]::Move($stagedSource, $backend)
    } finally {
        $staging = Get-Item -LiteralPath $stage -Force
        if ($staging.Parent.FullName -eq $setup.TrimEnd('\') -and !($staging.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $staging.FullName -Recurse -Force
        }
    }
}

function Build-Runner([string]$DiscPath) {
    if (!(Test-Path -LiteralPath $compiler -PathType Leaf) -or !(Test-Path -LiteralPath $envScript -PathType Leaf)) {
        $LASTEXITCODE = 0
        & (Join-Path $backend 'scripts\portable.ps1') -Dir $toolchain
        if ($LASTEXITCODE -ne 0) { throw 'The portable toolchain setup failed.' }
    }

    if ($toolchain -match '[[\]]') {
        # Escape brackets in the pinned CMake release's compiler-module glob.
        $module = Join-Path $toolchain 'cmake\share\cmake-4.4\Modules\CMakeCompilerIdDetection.cmake'
        $content = [IO.File]::ReadAllText($module)
        $unescaped = '${CMAKE_ROOT}/Modules/Compiler/*-'
        if ($content.Contains($unescaped)) {
            $declaration = 'function(compiler_id_detection outvar lang)'
            if (!$content.Contains($declaration)) { throw 'Unexpected CMake compiler detection module.' }
            $updated = $content.Replace($declaration, @'
function(compiler_id_detection outvar lang)
  string(REGEX REPLACE "([][])" "[\\1]" compiler_module_root "${CMAKE_ROOT}")
'@).Replace($unescaped, '${compiler_module_root}/Modules/Compiler/*-')
            $stagedModule = "$module.rd2"
            [IO.File]::WriteAllText($stagedModule, $updated)
            [IO.File]::Replace($stagedModule, $module, [NullString]::Value)
        }
    }

    . $envScript -Quiet
    $env:MSYSTEM = 'MINGW64'
    $env:PS2_PORT_DIRECT_ISO = '1'
    $env:PS2_JOBS = [Math]::Min(8, [Environment]::ProcessorCount)
    $env:CXX = $compiler.Replace('\', '/')
    Push-Location -LiteralPath $backend
    try {
        & (Join-Path $toolchain 'mingit\usr\bin\bash.exe') scripts/port.sh $game $DiscPath.Replace('\', '/') --native-only --no-explore
        if ($LASTEXITCODE -ne 0) { throw "The recompilation build exited with code $LASTEXITCODE." }
    } finally {
        Pop-Location
    }
    $elf = Join-Path $backend "games\$game\disc\SLES_526.38"
    if ((Get-FileHash -LiteralPath $elf).Hash -ne $sources.Disc.ElfSHA256) {
        throw 'The extracted executable does not match SLES-52638 v1.02.'
    }
    if (!(Test-Path -LiteralPath $runner -PathType Leaf) -or !(Test-Path -LiteralPath $sdl -PathType Leaf)) {
        throw 'The build did not produce both the runner and SDL2.dll.'
    }
    [IO.File]::WriteAllText($marker, $game)
}

$discHandle = $null
$lock = $null
try {
    try {
        $discPath = (Resolve-Path -LiteralPath $Disc).ProviderPath
        $discHandle = [IO.File]::Open($discPath, 'Open', 'Read', 'Read')
        if ($discHandle.Length -ne $sources.Disc.Size -or
            (Get-FileHash -InputStream $discHandle -Algorithm SHA256).Hash -ne $sources.Disc.SHA256) {
            throw 'Expected the reference PAL SLES-52638 v1.02 ISO.'
        }
    } catch {
        [Console]::Error.WriteLine("Unable to use this disc. $($_.Exception.Message)")
        exit 2
    }

    if (!(Test-Ready)) {
        if ($Direct) { throw 'This build is incomplete. Run once without --direct.' }
        [void][IO.Directory]::CreateDirectory($setup)
        $lock = [IO.File]::Open((Join-Path $setup '.rd2-setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
        $setupTemp = Join-Path $setup 'temp'
        [void][IO.Directory]::CreateDirectory($setupTemp)
        $env:TEMP = $setupTemp
        $env:TMP = $setupTemp
        if (!(Test-Ready)) {
            if (!(Test-Path -LiteralPath $backend -PathType Container)) { Install-Backend }
            Build-Runner $discPath
            Write-Host 'Setup completed.'
        }
        $lock.Dispose()
        $lock = $null
    }

    [IO.File]::WriteAllText((Join-Path $DataDirectory 'disc-path.txt'), $discPath)
    if ($SetupOnly) { exit 0 }

    $runtimeTemp = Join-Path $DataDirectory 'temp'
    [void][IO.Directory]::CreateDirectory($runtimeTemp)
    $env:TEMP = $runtimeTemp
    $env:TMP = $runtimeTemp
    $env:PS2_VU_CXX = $compiler
    $display = if ($Fullscreen) { '--fullscreen' } else { '--window' }
    $gameArgs = @('--disc', $discPath, '--pal', $display, '--game-dir', $DataDirectory)
    if (!$NoSave) { $gameArgs += @('--memcard', (Join-Path $DataDirectory 'toca-sles-52638.ps2')) }
    if ($Replay) { $gameArgs += @('--replay', $Replay) }
    if ($FrameLimit) { $gameArgs += @('--frames', [string]$FrameLimit) }
    Push-Location -LiteralPath $DataDirectory
    try {
        & $runner @gameArgs
        exit $LASTEXITCODE
    } finally {
        Pop-Location
    }
} catch {
    [Console]::Error.WriteLine("Windows setup or launch failed. $($_.Exception.Message)")
    exit 3
} finally {
    if ($lock) { $lock.Dispose() }
    if ($discHandle) { $discHandle.Dispose() }
}
