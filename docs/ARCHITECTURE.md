# Architecture

CodeGuard OS v0.1 is a local-first browser application. The browser UI talks to a FastAPI server running on the same PC. The backend runs the scanner and stores results in SQLite.

```mermaid
flowchart LR
  U["User Browser"] --> W["Next.js Web UI"]
  W --> A["FastAPI Local API"]
  A --> X["Safe Extractor"]
  X --> F["File Reader"]
  F --> L["Language Detector"]
  L --> E["Scanner Engine"]
  E --> S["Scanners"]
  S --> Q["Score Engine"]
  Q --> D["SQLite Database"]
  Q --> R["HTML/PDF Reports"]
  D --> A
  R --> A
  A --> W
```

## Local Data

- `data/codeguard.db`: scan history, issues, reports, and metadata.
- `uploads/`: uploaded ZIP files and extracted project folders.
- `reports/`: generated report files.

## Security Boundary

The scanner reads project files as data. It must not execute uploaded code. The upload extractor must block path traversal, unsafe symlinks, executable scripts, and oversized files.

## v0.1 Process

1. User uploads a ZIP or selects a local folder.
2. API creates a project and scan record.
3. Extractor validates and extracts files.
4. File reader builds a normalized file tree.
5. Language detector identifies language and framework signals.
6. Scanner engine runs each scanner.
7. Score engine calculates summary scores.
8. Issues and report paths are saved to SQLite.
9. UI displays scan result and allows report export.
