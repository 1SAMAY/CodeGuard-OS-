param(
    [switch]$SkipInstall,
    [string]$PythonPath
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ApiDir = Join-Path $Root "apps\api"
$DesktopDir = Join-Path $Root "desktop"
$BuildDir = Join-Path $Root "build"
$VenvDir = Join-Path $Root ".venv-build"
$PyInstallerDist = Join-Path $Root "dist\pyinstaller"
$PyInstallerWork = Join-Path $Root "build\pyinstaller"
$BackendTarget = Join-Path $DesktopDir "build-resources\backend"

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

function Resolve-PythonLauncher {
    if ($PythonPath) {
        $fullPath = [System.IO.Path]::GetFullPath($PythonPath)
        if (-not (Test-Path -LiteralPath $fullPath)) {
            throw "PythonPath does not exist: $fullPath"
        }
        return [pscustomobject]@{ Command = $fullPath; Arguments = @() }
    }

    foreach ($candidate in @("python.exe", "py.exe", "python3.exe")) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($cmd) {
            $args = if ($candidate -eq "py.exe") { @("-3") } else { @() }
            return [pscustomobject]@{ Command = $cmd.Source; Arguments = $args }
        }
    }

    throw "Required command not found: Python. Install Python on the build machine or pass -PythonPath."
}

function Invoke-PythonLauncher {
    param(
        [object]$Launcher,
        [string[]]$Arguments
    )

    Invoke-Native -FilePath $Launcher.Command -Arguments @($Launcher.Arguments + $Arguments)
}

function Reset-ProjectDirectory {
    param([string]$Path)

    $fullPath = [System.IO.Path]::GetFullPath($Path)
    $rootPath = [System.IO.Path]::GetFullPath($Root)
    if (-not $fullPath.StartsWith($rootPath, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to clean a path outside the project: $fullPath"
    }

    if (Test-Path -LiteralPath $fullPath) {
        Remove-Item -LiteralPath $fullPath -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $fullPath | Out-Null
}

$PythonLauncher = Resolve-PythonLauncher

if (-not (Test-Path -LiteralPath $VenvDir)) {
    Invoke-PythonLauncher -Launcher $PythonLauncher -Arguments @("-m", "venv", $VenvDir)
}

$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
if ($SkipInstall) {
    Invoke-Native -FilePath $PythonExe -Arguments @("-m", "PyInstaller", "--version")
} else {
    Invoke-Native -FilePath $PythonExe -Arguments @("-m", "pip", "install", "--upgrade", "pip")
    Invoke-Native -FilePath $PythonExe -Arguments @("-m", "pip", "install", "-r", (Join-Path $ApiDir "requirements.txt"), "pyinstaller")
}

Reset-ProjectDirectory $PyInstallerDist
New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null

Invoke-Native -FilePath $PythonExe -Arguments @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--noconsole",
    "--name", "codeguard-backend",
    "--distpath", $PyInstallerDist,
    "--workpath", $PyInstallerWork,
    "--specpath", $BuildDir,
    "--paths", $Root,
    "--add-data", "$Root\apps\api\db\schema.sql;apps\api\db",
    "--add-data", "$Root\packages\rules;packages\rules",
    (Join-Path $DesktopDir "backend_entry.py")
)

Reset-ProjectDirectory $BackendTarget
Copy-Item -LiteralPath (Join-Path $PyInstallerDist "codeguard-backend.exe") -Destination (Join-Path $BackendTarget "codeguard-backend.exe") -Force
