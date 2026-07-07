param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$DesktopDir = Join-Path $Root "desktop"
$BuildDir = Join-Path $Root "build"
$ReleaseDir = Join-Path $Root "release"

function Invoke-Native {
    param(
        [string]$FilePath,
        [string[]]$Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
    }
}

$NpmCmd = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if (-not $NpmCmd) {
    $NpmCmd = (Get-Command npm -CommandType Application -ErrorAction SilentlyContinue).Source
}
if (-not $NpmCmd) {
    throw "Required command not found: npm. Install Node.js on the build machine."
}

if (-not $SkipInstall) {
    Invoke-Native -FilePath $NpmCmd -Arguments @("install", "--prefix", $DesktopDir)
}

$env:CSC_IDENTITY_AUTO_DISCOVERY = "false"
$env:ELECTRON_BUILDER_CACHE = Join-Path $BuildDir "electron-builder-cache"
New-Item -ItemType Directory -Force -Path $env:ELECTRON_BUILDER_CACHE | Out-Null
Invoke-Native -FilePath $NpmCmd -Arguments @("run", "--prefix", $DesktopDir, "dist")

New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
$installer = Get-ChildItem -LiteralPath (Join-Path $DesktopDir "dist") -Filter "CodeGuardOS-Setup-*.exe" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if (-not $installer) {
    throw "Installer was not produced by electron-builder."
}

Copy-Item -LiteralPath $installer.FullName -Destination (Join-Path $ReleaseDir "CodeGuardOS-Setup.exe") -Force
