# CodeGuard OS

**CodeGuard OS** is an offline code security scanner that runs on a local PC. It scans ZIP uploads or local project folders, detects common security issues, calculates a security score, and generates a readable report without sending project code to the cloud.

This repository now includes a Windows desktop packaging layer. Normal users should install CodeGuard OS with `CodeGuardOS-Setup.exe`; Python, Node.js, and npm are only needed on the developer/build machine.

## Windows Desktop Installer

The desktop app uses Electron to start the packaged FastAPI scanner in the background, wait for `/health`, and load the existing Next.js UI in a native Windows window. The backend binds only to `127.0.0.1` and stores user data outside Program Files.

End-user install flow:

```text
Download CodeGuardOS-Setup.exe
Double click installer
Choose install folder
Install
Launch CodeGuard OS from Desktop or Start Menu
```

User files are stored here:

```text
Documents/CodeGuard OS/
  data/
  uploads/
  reports/
  logs/
  cache/
  settings/
```

Developer build command:

```powershell
.\build.ps1
```

Build output:

```text
release/CodeGuardOS-Setup.exe
```

Stage scripts are also available under `scripts/`:

- `scripts/package-backend.ps1`
- `scripts/package-frontend.ps1`
- `scripts/build-installer.ps1`
- `scripts/release.ps1`

## Why This Exists

Many scanners are cloud-first, complex to set up, or expensive for early projects. CodeGuard OS is built for a simpler promise:

- keep source code on the user's machine
- scan common security mistakes quickly
- show useful findings with file and line numbers
- generate a local report that can be shared or archived
- work without a hosted database

## Current v0.1 Target

The first release is a practical local scanner, not an enterprise SAST replacement.

Planned v0.1 features:

- ZIP upload and local project scanning
- safe ZIP extraction
- large ZIP upload support with local safety limits
- file tree reader with line numbers
- language and framework detection
- hardcoded secret scanning
- backend configuration scanning
- basic API pattern scanning
- dependency and Dockerfile checks
- severity-based scoring
- dashboard and report viewer
- HTML/PDF report export
- local scan history using SQLite

## Local-First Architecture

CodeGuard OS v0.1 does **not** use PostgreSQL, Redis, or a cloud database. Scan history is stored in a local SQLite file:

```text
data/codeguard.db
```

Generated artifacts stay local:

```text
uploads/   uploaded and extracted projects
reports/   generated HTML/PDF reports
data/      SQLite database
```

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js + TypeScript |
| Backend | FastAPI + Python |
| Scanner | Python |
| Storage | SQLite |
| Reports | HTML/PDF |
| Runtime | Local PC / offline-first |

## Repository Structure

```text
codeguard-os/
  apps/
    web/                  # Next.js browser UI
    api/                  # FastAPI local backend
  packages/
    scanner_core/         # scanner engine and modules
    rules/                # JSON security rules
    shared/               # shared Python models
  docs/                   # architecture, roadmap, task notes
  data/                   # local SQLite database
  uploads/                # local uploaded projects
  reports/                # generated reports
```

## Development Status

End-to-end local MVP is complete:

- local-first architecture selected
- SQLite schema created
- SQLite initializes on API startup
- `/health` reports app and database status
- database CLI initializer added
- ZIP uploads save into `uploads/{project_id}/`
- uploaded ZIPs extract into isolated `uploads/{project_id}/extracted/` folders
- extraction blocks path traversal, executable files, symlinks, and oversized files
- extraction blocks suspicious compression ratios, too many files, and oversized extracted output
- extraction counts project files and source lines
- readable file tree is built after extraction
- file reader skips binary files and ignored folders like `node_modules`, `.git`, `.next`, `dist`, `build`, and `venv`
- upload metadata now uses readable scanner file counts
- language and framework detection is saved to SQLite
- scanner engine deduplicates findings
- secret scanner includes 14 local rules
- backend scanner flags risky config patterns
- API scanner finds route-level validation, auth, error handling, upload, rate-limit, and raw-SQL risks
- dependency scanner checks package manifests, Dockerfiles, and env examples
- upload now runs a full synchronous local scan
- issues and scores are saved to SQLite
- HTML and PDF reports are generated offline in `reports/`
- scan history, scan detail, issue filtering, and report download APIs are available
- scan deletion cleans up the scan row, uploaded project files, and generated reports
- upload page supports drag-and-drop, file size preview, and dark mode
- upload creates real `projects` and `scans` rows
- upload returns `project_id` and `scan_id`
- scan status reads from SQLite
- FastAPI route stubs added
- typed backend response models added
- scanner engine structure added
- first secret scanner rule path working
- Next.js page placeholders added
- roadmap and architecture docs added

## Quick Start

Install backend dependencies:

```bash
cd codeguard-os
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt
```

Initialize the local SQLite database:

```bash
.venv\Scripts\python.exe -m apps.api.cli
```

Run the local API:

```bash
.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Check the backend:

```text
http://127.0.0.1:8000/health
```

Print a readable file tree for any local project:

```bash
.venv\Scripts\python.exe -m apps.api.cli file-tree C:\path\to\project
```

Detect language/framework signals:

```bash
.venv\Scripts\python.exe -m apps.api.cli detect-language C:\path\to\project
```

Run the local scanner engine:

```bash
.venv\Scripts\python.exe -m apps.api.cli scan C:\path\to\project
```

## Current API Flow

1. `POST /upload` accepts a ZIP file.
2. The API saves the ZIP under `uploads/{project_id}/`.
3. The ZIP is safely extracted.
4. The file reader builds a readable source tree.
5. Language/framework detection runs.
6. Scanner engine runs secret, backend, API, and dependency scanners.
7. Scores and issues are saved to SQLite.
8. Offline HTML and PDF reports are written under `reports/`.

Useful endpoints:

- `GET /health`
- `GET /upload/limits`
- `GET /scans`
- `GET /scans/{scan_id}`
- `GET /scans/{scan_id}/issues`
- `DELETE /scans/{scan_id}`
- `GET /reports/{scan_id}`
- `GET /reports/{scan_id}/download`
- `GET /reports/{scan_id}/download/pdf`

## Known v0.1 Limitations

- PDF export is a readable summary; the HTML report contains the full issue detail.
- The scanners are heuristic and will have false positives/false negatives.
- Scans run synchronously during upload for the local MVP.
- The frontend is functional and intentionally simple for v0.1.

Alternative if you manage Python globally:

```bash
python -m pip install -r apps/api/requirements.txt
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Run the web app after installing frontend dependencies:

```bash
cd apps/web
pnpm install
pnpm dev
```

Open:

```text
http://127.0.0.1:3000
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [25-Day Roadmap](docs/ROADMAP.md)
- [Rules Format](docs/RULES.md)
- [Day-To-Day Tasks](docs/DAY_TO_DAY_TASKS.md)

## Version Goal

v0.1 target: a working local/offline scanner that can scan real projects and generate useful security reports.
