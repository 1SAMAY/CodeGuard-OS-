param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$WebDir = Join-Path $Root "apps\web"
$DesktopResources = Join-Path $Root "desktop\build-resources"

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
    Invoke-Native -FilePath $NpmCmd -Arguments @("install", "--prefix", $WebDir)
}

Invoke-Native -FilePath $NpmCmd -Arguments @("run", "--prefix", $WebDir, "build")

$FrontendTarget = Join-Path $DesktopResources "frontend"
if (Test-Path -LiteralPath $FrontendTarget) {
    Remove-Item -LiteralPath $FrontendTarget -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $FrontendTarget | Out-Null
Copy-Item -Path (Join-Path $WebDir "out\*") -Destination $FrontendTarget -Recurse -Force
