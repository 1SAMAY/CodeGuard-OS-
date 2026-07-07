param(
    [switch]$SkipInstall,
    [string]$PythonPath
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
& (Join-Path $Root "release.ps1") -SkipInstall:$SkipInstall -PythonPath $PythonPath
