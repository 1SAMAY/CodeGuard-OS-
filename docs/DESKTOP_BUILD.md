# CodeGuard OS Windows Desktop Build

This project packages the existing FastAPI backend, Next.js frontend, SQLite database, reports, ZIP upload flow, and scanner engine into a Windows desktop app using Electron.

## Runtime Architecture

Electron starts `codeguard-backend.exe` with `windowsHide: true`, chooses an available localhost port starting at `8765`, waits for `/health`, then opens the exported Next.js frontend through the private `app://codeguard-os/` protocol.

The backend binds only to `127.0.0.1`. User data is stored under:

```text
Documents\CodeGuard OS\
  uploads\
  reports\
  data\
  logs\
  cache\
  settings\
```

The installer installs application binaries under `Program Files`, while scans, reports, logs, settings, uploads, and cache files stay in the user's Documents folder.

## Build

Run one command from the project root on Windows:

```powershell
.\build.ps1
```

The pipeline performs:

1. Generate the Windows icon.
2. Install frontend and Electron packaging dependencies.
3. Export the Next.js frontend.
4. Package the FastAPI backend with PyInstaller as `codeguard-backend.exe`.
5. Stage Electron resources.
6. Generate the NSIS installer.
7. Copy the final installer to `release\CodeGuardOS-Setup.exe`.

If dependencies are already installed, use:

```powershell
.\build.ps1 -SkipInstall
```

If Python is not on `PATH`, pass its executable:

```powershell
.\build.ps1 -PythonPath C:\Path\To\python.exe
```

## Installer Behavior

The NSIS installer is configured for a commercial Windows flow:

- Welcome page
- License page
- Install folder selection
- Desktop shortcut
- Start Menu shortcut
- Progress page
- Finish page
- Launch application checkbox

The generated installer is:

```text
release\CodeGuardOS-Setup.exe
```
