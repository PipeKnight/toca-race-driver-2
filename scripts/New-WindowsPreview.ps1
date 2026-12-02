[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$BackendArchive,
    [string]$ChdArchive,
    [string]$Destination = (Join-Path (Split-Path -Parent $PSScriptRoot) 'build/windows-preview-x64'),
    [switch]$CatalogAsset
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$manifest = Join-Path $PSScriptRoot 'WindowsPreviewSources.psd1'
$sources = Import-PowerShellDataFile -LiteralPath $manifest
$archive = (Resolve-Path -LiteralPath $BackendArchive).ProviderPath
if ((Get-FileHash -LiteralPath $archive).Hash -ne $sources.Backend.SHA256) {
    throw 'The upstream v0.0.5 archive SHA-256 does not match.'
}
if (!$ChdArchive) { $ChdArchive = Join-Path (Split-Path -Parent $archive) $sources.Chd.File }
if (!(Test-Path -LiteralPath $ChdArchive -PathType Leaf) -or
    (Get-FileHash -LiteralPath $ChdArchive).Hash -ne $sources.Chd.SHA256) {
    throw "Pass pinned $($sources.Chd.File) with -ChdArchive. Source: $($sources.Chd.Url)"
}
$chd = (Resolve-Path -LiteralPath $ChdArchive).ProviderPath
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (!(Test-Path -LiteralPath $compiler -PathType Leaf)) { throw 'The Windows .NET Framework C# compiler is unavailable.' }

$destinationPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
[void][IO.Directory]::CreateDirectory($destinationPath)
$exeName = if ($CatalogAsset) { 'RaceDriver2Recomp-Windows-x64.exe' } else { 'RaceDriver2Recomp.exe' }
$exe = Join-Path $destinationPath $exeName
$stage = Join-Path $destinationPath ('.RaceDriver2Recomp-' + [Guid]::NewGuid().ToString('N'))
$response = "$stage.rsp"
$stagedExe = "$stage.exe"
$resources = [ordered]@{
    'support/Launch-Windows.ps1' = (Join-Path $PSScriptRoot 'Launch-Windows.ps1')
    'support/Inspect-GameDisc.py' = (Join-Path $PSScriptRoot 'Inspect-GameDisc.py')
    'support/recomplauncher.json' = (Join-Path $root 'recomplauncher.json')
    'support/WindowsPreviewSources.psd1' = $manifest
    "support/sources/$($sources.Backend.File)" = $archive
    "support/sources/$($sources.Chd.File)" = $chd
}
foreach ($patch in $sources.Patches) { $resources["support/patches/$patch"] = Join-Path $root "patches/$patch" }
$resources['support/patches/LICENSE'] = Join-Path $root 'patches/LICENSE'
$options = @('/nologo', '/optimize+', '/target:exe', '/platform:x64', '/reference:System.Windows.Forms.dll', "/out:`"$stagedExe`"")
foreach ($resource in $resources.GetEnumerator()) {
    $options += "/resource:`"$($resource.Value)`",$($resource.Key),private"
}
$options += '"' + (Join-Path $PSScriptRoot 'RaceDriver2Recomp.cs') + '"'
try {
    [IO.File]::WriteAllLines($response, [string[]]$options, [Text.Encoding]::UTF8)
    & $compiler "@$response"
    if ($LASTEXITCODE -ne 0) { throw "Could not build the Windows launcher (exit code $LASTEXITCODE)." }
    if ([IO.File]::Exists($exe)) {
        [IO.File]::Replace($stagedExe, $exe, [NullString]::Value, $true)
    } else {
        [IO.File]::Move($stagedExe, $exe)
    }
} finally {
    [IO.File]::Delete($response)
    [IO.File]::Delete($stagedExe)
}
Copy-Item -LiteralPath (Join-Path $root 'recomplauncher.json') -Destination $destinationPath -Force
if ($CatalogAsset) {
    $hash = (Get-FileHash -LiteralPath $exe).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText("$exe.sha256", "$hash  $exeName`n")
}
Write-Host "Windows preview executable built at $exe"
