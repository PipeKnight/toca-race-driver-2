[CmdletBinding()]
param(
    [string]$LauncherAssembly,
    [Parameter(Mandatory)][string]$Disc,
    [Parameter(Mandatory)][string]$DataDirectory,
    [Parameter(Mandatory)][string]$SetupDirectory,
    [switch]$Direct,
    [switch]$SetupOnly,
    [switch]$InspectDisc,
    [switch]$Fullscreen,
    [switch]$Widescreen,
    [switch]$WideCamera,
    [switch]$NoSave,
    [string]$Replay,
    [uint32]$FrameLimit
)

$ErrorActionPreference = 'Stop'
$sources = Import-PowerShellDataFile -LiteralPath (Join-Path $PSScriptRoot 'WindowsPreviewSources.psd1')
$backendInfo = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'WindowsBackend.json') -Raw | ConvertFrom-Json
$setup = [IO.Path]::GetFullPath($SetupDirectory)
if ($setup.Length -gt [IO.Path]::GetPathRoot($setup).Length) { $setup = $setup.TrimEnd('\') }
$patches = @($sources.Patches | ForEach-Object { Join-Path $PSScriptRoot "patches\$_" })
$patchHash = $backendInfo.patch_key
$backend = Join-Path $setup "backend-$($backendInfo.revision)-$patchHash"
$toolchain = Join-Path $setup 'tools'
$envScript = Join-Path $toolchain 'env.ps1'
$compiler = Join-Path $toolchain 'llvm-mingw\bin\clang++.exe'

function Set-RaceDriver2AutoScale([string]$Cache) {
    $env:PS2_AUTO_SCALE_MARKER = $null
    if ($env:PS2_AUTO_SCALE -eq '1') { $env:PS2_SCALE = '2' }
}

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
    $chdArchive = Join-Path $PSScriptRoot "sources\$($sources.Chd.File)"
    if ((Get-FileHash -LiteralPath $chdArchive).Hash -ne $sources.Chd.SHA256) {
        throw 'The packaged libchdr archive checksum does not match.'
    }
    $stage = Join-Path $setup ('.extract-' + [Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($stage)
    try {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory($archive, $stage)
        $stagedSource = Join-Path $stage $sources.Backend.Directory
        # tar.exe reads its arguments in the old code page and cannot open a folder with letters outside it. It runs inside the folder with a plain name.
        $chdCopy = Join-Path $stagedSource $sources.Chd.File
        Copy-Item -LiteralPath $chdArchive -Destination $chdCopy
        Push-Location -LiteralPath $stagedSource
        try {
            & "$env:SystemRoot\System32\tar.exe" -xf $sources.Chd.File
            if ($LASTEXITCODE -ne 0) { throw 'Could not extract the pinned libchdr archive.' }
        } finally { Pop-Location }
        Remove-Item -LiteralPath $chdCopy -Force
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
        Initialize-VerifiedTools $toolchain (Join-Path $stagedSource 'scripts/portable.ps1') $LauncherAssembly -Progress:$SetupOnly
        $git = Join-Path $toolchain 'mingit\cmd\git.exe'
        foreach ($name in 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR') {
            [Environment]::SetEnvironmentVariable($name, $null, 'Process')
        }
        $env:GIT_CEILING_DIRECTORIES = $stage
        foreach ($patch in $patches) {
            & $git -C $stagedSource apply --no-index -- $patch
            if ($LASTEXITCODE -ne 0) { throw "Could not apply $(Split-Path -Leaf $patch)." }
        }
        [IO.Directory]::Move($stagedSource, $backend)
    } finally {
        $staging = Get-Item -LiteralPath $stage -Force
        if ($staging.Parent.FullName -eq $setup.TrimEnd('\') -and !($staging.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $staging.FullName -Recurse -Force
        }
    }
}

function Build-Runner([string]$DiscPath, [string]$Game, [switch]$ReaderOnly) {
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

    . $envScript -Quiet -Keep RECOMPLAUNCHER, RECOMPLAUNCHER_MODE, RECOMPLAUNCHER_DATA, PS2_EXACT_GS_READS, PS2_LOW_SPEC_PROFILE, PS2_HW_CHECK_THREADS, PS2_NO_VU_THREAD, PS2_ONE_THREAD, PS2_EE_LIVE_JOBS, PS2_VU_LIVE_JOBS, PS2_ROAD_AF, PS2_MIP_FILTER, PS2_PREWARM_ULTRA, PS2_SCALE, PS2_AUTO_SCALE, PS2_WINDOW_SIZE, PS2_GPU_BACKEND, PS2_TOCA_SDL_PRESENT, PS2_TOCA_RETRY_VULKAN, PS2_SDL_RENDERER, SDL_RENDER_DRIVER, PS2_PAD_PROFILE, PS2_WHEEL_FFB, PS2_WHEEL_FFB_INVERT
    $env:MSYSTEM = 'MINGW64'
    $env:PS2_PORT_DIRECT_ISO = '1'
    $jobLimit = if ($env:PS2_LOW_SPEC_PROFILE) { 2 } else { 8 }
    $env:PS2_JOBS = [Math]::Min($jobLimit, [Environment]::ProcessorCount)
    if (!$env:PS2_LOW_SPEC_PROFILE) {
        # Never more compilers than the memory can hold: 1 GB for each.
        try {
            $memory = (Get-WmiObject Win32_ComputerSystem -ErrorAction Stop).TotalPhysicalMemory
            $env:PS2_JOBS = [Math]::Max(1, [Math]::Min([int]$env:PS2_JOBS, [int][Math]::Round($memory / 1GB)))
        } catch { $env:PS2_JOBS = [Math]::Min(4, [int]$env:PS2_JOBS) }
    }
    $env:PS2_KEEP_DOWNLOADS = '1'
    if ($SetupOnly) { $env:PS2_PROGRESS = '1' }
    $env:CC = (Join-Path $toolchain 'llvm-mingw\bin\clang.exe').Replace('\', '/')
    $env:CXX = $compiler.Replace('\', '/')
    $env:PS2_LIBCHDR_DIR = (Join-Path $backend $sources.Chd.Directory).Replace('\', '/')
    $env:PS2_PORT_DVD_READER_ONLY = if ($ReaderOnly) { '1' } else { '0' }
    Push-Location -LiteralPath $backend
    try {
        & (Join-Path $toolchain 'mingit\usr\bin\bash.exe') scripts/port.sh $Game $DiscPath.Replace('\', '/') --native-only --no-explore
        if ($LASTEXITCODE -ne 0) { throw "The recompilation build exited with code $LASTEXITCODE." }
    } finally {
        Pop-Location
    }
    if ($ReaderOnly) { return }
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
    } catch {
        [Console]::Error.WriteLine("Unable to use this disc. $($_.Exception.Message)")
        exit 2
    }

    if ($SetupOnly) { Write-Output 'progress 0.05 Preparing the local tools' }
    [void][IO.Directory]::CreateDirectory($setup)
    try {
        $lock = [IO.File]::Open((Join-Path $setup '.rd2-setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    } catch [IO.IOException] { throw 'Another instance is preparing the local build.' }
    $helperPath = Join-Path $PSScriptRoot 'VerifiedTools.ps1'
    if ($PSVersionTable.PSVersion.Major -le 5) { $helperPath = [Management.Automation.WildcardPattern]::Escape($helperPath) }
    . $helperPath
    $setupTemp = Join-Path $setup 'temp'
    [void][IO.Directory]::CreateDirectory($setupTemp)
    $env:TEMP = $setupTemp
    $env:TMP = $setupTemp
    if (!(Test-Path -LiteralPath $backend -PathType Container)) {
        if ($Direct) { throw 'This build is incomplete. Run once without --direct.' }
        Install-Backend
    } else {
        Initialize-VerifiedTools $toolchain (Join-Path $backend 'scripts/portable.ps1') $LauncherAssembly -ReadOnly:$Direct
    }
    if ([IO.Path]::GetExtension($discPath) -ieq '.chd') {
        $reader = Join-Path $backend 'build\dvd-reader\ps2dvdread.exe'
        if (!(Test-Path -LiteralPath $reader -PathType Leaf)) {
            if ($Direct) { throw 'Run --prepare with the DVD CHD before using --direct.' }
            Build-Runner $discPath 'disc-inspection' -ReaderOnly | Out-Host
        }
        $env:PS2_DVD_READER = $reader
    }
    $identityJson = & (Join-Path $toolchain 'python\python.exe') -B -I (Join-Path $PSScriptRoot 'Inspect-GameDisc.py') $backend (Join-Path $PSScriptRoot 'recomplauncher.json') RD2 $discPath
    if ($LASTEXITCODE -ne 0) { exit 2 }
    if ($InspectDisc) { Write-Output $identityJson; exit 0 }

    $identity = $identityJson | ConvertFrom-Json
    if (!$NoSave -and !$SetupOnly) {
        # The running game holds this lock. A second game would get no memory card and could not save.
        try {
            [IO.File]::Open((Join-Path $DataDirectory "toca-$($identity.serial.ToLowerInvariant()).ps2.lock"), 'Open', 'ReadWrite', 'ReadWrite').Dispose()
        } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
        } catch [IO.IOException] { throw 'The game is already running. Close it before you start it again.' }
    }
    $game = 'rd2-' + $identity.serial.ToLowerInvariant() + '-' + $identity.elf
    $runnerDirectory = Join-Path $backend "build\native-$game"
    $runner = Join-Path $runnerDirectory 'ps2run.exe'
    $sdl = Join-Path $runnerDirectory 'SDL2.dll'
    $marker = Join-Path $runnerDirectory '.rd2-ready'
    $runtimeCache = Join-Path $DataDirectory "cache\runtime\$patchHash\$game"
    $built = $false
    if (!(Test-Ready)) {
        if ($Direct) { throw 'This build is incomplete. Run once without --direct.' }
        if ($SetupOnly) { Write-Output "progress 0.15 Recompiling $($identity.serial) $($identity.version)" }
        Build-Runner $discPath $game
        $built = $true
        Write-Host 'Setup completed.'
    }
    & (Join-Path $toolchain 'python/python.exe') -B -I (Join-Path $PSScriptRoot 'Run-PreparedWindows.py') --stage-runtime $compiler $runner
    if ($LASTEXITCODE) { throw 'Could not stage the Windows runner dependencies. Run setup again.' }
    $readyMessage = 'progress 1 Ready to play'
    if (($SetupOnly -or $built) -and $identity.serial -eq 'SLES-52638' -and
        $identity.version -eq '1.02' -and $identity.video -eq 'PAL') {
        $warmArgs = @('--disc', $discPath, '--runner', $runner, '--compiler', $compiler, '--cache', $runtimeCache)
        if ($SetupOnly) { $warmArgs += '--progress' }
        & (Join-Path $toolchain 'python\python.exe') -B -I (Join-Path $PSScriptRoot 'Warm-Hockenheim.py') @warmArgs
        if ($LASTEXITCODE) {
            Write-Warning 'Hockenheimring warm-up failed. Live compilation remains available.'
            $readyMessage = 'progress 1 Setup complete. Cache preparation failed. First launch will compile during play.'
        }
    }
    if (!$Direct) {
        # All vector programs of this disc, so that none is compiled while driving. The game compiles what is missing, so this never stops the setup.
        $programOptions = @('--disc', $discPath, '--runner', $runner, '--compiler', $compiler, '--cache', $runtimeCache)
        if ($SetupOnly) { $programOptions += '--progress' }
        & (Join-Path $toolchain 'python\python.exe') -B -I (Join-Path $PSScriptRoot 'Warm-Programs.py') @programOptions
        # The graphics driver compiles the shaders now and not behind a black window. Its result never stops the setup.
        $cardArgs = @('--disc', $discPath, '--runner', $runner, '--compiler', $compiler, '--cache', $runtimeCache,
            '--revision', $patchHash, '--video', $identity.video)
        if ($SetupOnly) { $cardArgs += '--progress' }
        & (Join-Path $toolchain 'python\python.exe') -B -I (Join-Path $PSScriptRoot 'Warm-Card.py') @cardArgs
        $global:LASTEXITCODE = 0
    }
    $lock.Dispose()
    $lock = $null

    [IO.File]::WriteAllText((Join-Path $DataDirectory 'disc-path.txt'), $discPath)
    if ($SetupOnly) { Write-Output $readyMessage; exit 0 }

    $runtimeTemp = Join-Path $DataDirectory 'temp'
    [void][IO.Directory]::CreateDirectory($runtimeTemp)
    $env:TEMP = $runtimeTemp
    $env:TMP = $runtimeTemp
    Set-RaceDriver2AutoScale $runtimeCache
    if ($env:PS2_GPU_BACKEND -eq 'vulkan') {
        $copyMode = & (Join-Path $toolchain 'python\python.exe') -B -I (Join-Path $PSScriptRoot 'Run-PreparedWindows.py') --check-vulkan-copy
        if ($LASTEXITCODE -eq 0 -and $copyMode -eq 'sdl') {
            $env:PS2_SDL_RENDERER = '1'
            $env:SDL_RENDER_DRIVER = 'direct3d11'
            Write-Host 'Using an accelerated SDL window copy for low-scale Vulkan. Use --presentation standard for direct output.'
        }
    }
    if (!$env:PS2_EXACT_GS_READS) { $env:PS2_EXACT_GS_READS = '1' }
    $env:PS2_VU_CXX = $compiler
    # button layouts of controllers that SDL does not know
    if (!$env:PS2_PAD_LIST) { $env:PS2_PAD_LIST = Join-Path $PSScriptRoot 'third_party/gamecontrollerdb/gamecontrollerdb.txt' }
    if (!$env:PS2_EE_LIVE) { $env:PS2_EE_LIVE = Join-Path $runtimeCache 'ee' }
    if (!$env:PS2_VU_LIVE) { $env:PS2_VU_LIVE = Join-Path $runtimeCache 'vu' }
    if ($env:RECOMPLAUNCHER -eq '1' -and !$env:PS2_RECORD) { $env:PS2_RECORD = '0' }
    $display = if ($Fullscreen) { '--fullscreen' } else { '--window' }
    $gameArgs = @('--disc', $discPath, $display, '--game-dir', $DataDirectory)
    if ($identity.video -eq 'PAL') { $gameArgs += '--pal' }
    if (!$NoSave) { $gameArgs += @('--memcard', (Join-Path $DataDirectory "toca-$($identity.serial.ToLowerInvariant()).ps2")) }
    if ($Replay) { $gameArgs += @('--replay', $Replay) }
    if ($WideCamera) { $env:PS2_WIDE_CAMERA = "1" }
    if ($Widescreen -or $WideCamera) { $gameArgs += '--widescreen' }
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
