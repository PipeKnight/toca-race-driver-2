[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$Disc,
    [Parameter(Mandatory)]
    [string]$BackendArchive,
    [Parameter(Mandatory)]
    [string]$PortableToolchain,
    [string]$DependencyCache,
    [ValidateRange(1, 16)]
    [int]$Jobs = 6
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$local = Join-Path $root 'local'
$backend = Join-Path $local 'ps2-native-recomp-6753caa7e348e86d3a47f1337602522bc476d17e'
$archive = (Resolve-Path -LiteralPath $BackendArchive).Path
$discPath = (Resolve-Path -LiteralPath $Disc).Path
$environment = Join-Path (Resolve-Path -LiteralPath $PortableToolchain).Path 'env.ps1'
$archiveHash = 'E26E1ABCF48CB087FBE246B6A2013410A3D2131B4D490211799171E5FDBD6E04'
if ((Get-FileHash -LiteralPath $archive).Hash -ne $archiveHash) {
    throw 'The ps2nr backend archive SHA-256 does not match.'
}
if (!(Test-Path -LiteralPath $discPath -PathType Leaf)) {
    throw 'Choose the PS2 DVD ISO to build.'
}

$null = New-Item -ItemType Directory -Force -Path $local
if (!(Test-Path -LiteralPath $backend)) {
    tar.exe -xf $archive -C $local
    if ($LASTEXITCODE -ne 0) { throw 'Extracting the pinned backend failed.' }
}
if ($DependencyCache) {
    foreach ($dependency in 'wgpu-native', 'sdl2', 'dxc') {
        $source = Join-Path $DependencyCache $dependency
        $destination = Join-Path $backend "third_party/$dependency"
        if (!(Test-Path -LiteralPath $destination) -and (Test-Path -LiteralPath $source)) {
            Copy-Item -LiteralPath $source -Destination $destination -Recurse
        }
    }
}

$null = New-Item -ItemType Directory -Force -Path "$local/temp"
$env:TEMP = "$local/temp"
$env:TMP = $env:TEMP
$env:MSYSTEM = 'MINGW64'
$env:PS2_JOBS = [string]$Jobs
. $environment -Quiet -Keep 'MSYSTEM', 'PS2_JOBS'
$discPath = $discPath.Replace('\', '/')
Push-Location -LiteralPath $backend
try {
    $discInfo = (python scripts/disc.py info $discPath) -join "`n"
    if ($LASTEXITCODE -ne 0 -or $discInfo -notmatch 'SLES_526\.38;1' -or
        $discInfo -notmatch '(?m)^VER\s*=\s*1\.02\s*$' -or
        $discInfo -notmatch '(?m)^VMODE\s*=\s*PAL\s*$') {
        throw 'Use the PAL SLES-52638 v1.02 reference disc for this probe.'
    }
    bash scripts/port.sh rd2-sles-52638 $discPath --native-only --no-explore
    if ($LASTEXITCODE -ne 0) { throw "The native build failed with exit code $LASTEXITCODE." }
    $elf = 'games/rd2-sles-52638/disc/SLES_526.38'
    if ((Get-FileHash -LiteralPath $elf).Hash -ne '64457F06EF5331E2627E14B694607FBED9D455F263A3D9E614B69490AF4B6CEB') {
        throw 'The extracted ELF SHA-256 differs from the reference executable.'
    }
}
finally {
    Pop-Location
}
