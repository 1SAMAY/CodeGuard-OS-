param(
    [switch]$SkipInstall,
    [string]$PythonPath
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$ApiDir = Join-Path $Root "apps\api"
$WebDir = Join-Path $Root "apps\web"
$DesktopDir = Join-Path $Root "desktop"
$BuildDir = Join-Path $Root "build"
$PyInstallerDist = Join-Path $Root "dist\pyinstaller"
$PyInstallerWork = Join-Path $Root "build\pyinstaller"
$DesktopResources = Join-Path $DesktopDir "build-resources"
$ReleaseDir = Join-Path $Root "release"

function Invoke-Step {
    param(
        [string]$Name,
        [scriptblock]$Command
    )

    Write-Host ""
    Write-Host "==> $Name" -ForegroundColor Cyan
    & $Command
}

function Assert-Command {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command not found: $Name"
    }
}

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

function Resolve-Npm {
    $cmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }

    $cmd = Get-Command npm -CommandType Application -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }

    throw "Required command not found: npm. Install Node.js for the build machine."
}

function Resolve-PythonLauncher {
    if ($PythonPath) {
        $fullPath = [System.IO.Path]::GetFullPath($PythonPath)
        if (-not (Test-Path -LiteralPath $fullPath)) {
            throw "PythonPath does not exist: $fullPath"
        }
        return [pscustomobject]@{ Command = $fullPath; Arguments = @() }
    }

    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd) {
        return [pscustomobject]@{ Command = $cmd.Source; Arguments = @() }
    }

    $cmd = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($cmd) {
        return [pscustomobject]@{ Command = $cmd.Source; Arguments = @("-3") }
    }

    $cmd = Get-Command python3.exe -ErrorAction SilentlyContinue
    if ($cmd) {
        return [pscustomobject]@{ Command = $cmd.Source; Arguments = @() }
    }

    throw "Required command not found: Python. Install Python for the build machine or pass -PythonPath C:\Path\To\python.exe."
}

function Invoke-PythonLauncher {
    param(
        [object]$Launcher,
        [string[]]$Arguments
    )

    Invoke-Native -FilePath $Launcher.Command -Arguments @($Launcher.Arguments + $Arguments)
}

function Reset-Directory {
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

Assert-Command node
$NpmCmd = Resolve-Npm
$PythonLauncher = Resolve-PythonLauncher

Invoke-Step "Generate Windows icon" {
    & (Join-Path $Root "scripts\create-icon.ps1") -OutputPath (Join-Path $DesktopDir "assets\icon.ico")
}

if (-not $SkipInstall) {
    Invoke-Step "Install frontend dependencies" {
        Invoke-Native -FilePath $NpmCmd -Arguments @("install", "--prefix", $WebDir)
    }

    Invoke-Step "Install Electron packaging dependencies" {
        Invoke-Native -FilePath $NpmCmd -Arguments @("install", "--prefix", $DesktopDir)
    }
}

Invoke-Step "Build static Next.js frontend" {
    Invoke-Native -FilePath $NpmCmd -Arguments @("run", "--prefix", $WebDir, "build")
}

Invoke-Step "Create backend build environment" {
    $VenvDir = Join-Path $Root ".venv-build"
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
}

Invoke-Step "Package FastAPI backend" {
    $PythonExe = Join-Path $Root ".venv-build\Scripts\python.exe"
    Reset-Directory $PyInstallerDist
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
}

Invoke-Step "Stage Electron resources" {
    Reset-Directory $DesktopResources
    New-Item -ItemType Directory -Force -Path (Join-Path $DesktopResources "backend") | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $DesktopResources "frontend") | Out-Null

    Copy-Item -LiteralPath (Join-Path $PyInstallerDist "codeguard-backend.exe") -Destination (Join-Path $DesktopResources "backend\codeguard-backend.exe") -Force
    Copy-Item -Path (Join-Path $WebDir "out\*") -Destination (Join-Path $DesktopResources "frontend") -Recurse -Force
}

Invoke-Step "Generate Windows installer" {
    $env:CSC_IDENTITY_AUTO_DISCOVERY = "false"
    $env:ELECTRON_BUILDER_CACHE = Join-Path $BuildDir "electron-builder-cache"
    New-Item -ItemType Directory -Force -Path $env:ELECTRON_BUILDER_CACHE | Out-Null
    Invoke-Native -FilePath $NpmCmd -Arguments @("run", "--prefix", $DesktopDir, "dist")
}

Invoke-Step "Publish installer artifact" {
    New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
    $installer = Get-ChildItem -LiteralPath (Join-Path $DesktopDir "dist") -Filter "CodeGuardOS-Setup-*.exe" |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1

    if (-not $installer) {
        throw "Installer was not produced by electron-builder."
    }

    $target = Join-Path $ReleaseDir "CodeGuardOS-Setup.exe"
    Copy-Item -LiteralPath $installer.FullName -Destination $target -Force
    Write-Host "Installer ready: $target" -ForegroundColor Green
}
