param(
    [switch]$SkipInstall,
    [string]$PythonPath
)

$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "package.ps1") -SkipInstall:$SkipInstall -PythonPath $PythonPath
