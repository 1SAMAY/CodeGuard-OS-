# CodeGuard OS Day-To-Day Tasks

Start date: June 24, 2026
Target v0.1 date: July 18, 2026

This file is for our working plan. The public README explains the project; this file tells us what to do each day.

## Build Rules

- Keep v0.1 local-first.
- Use SQLite, not PostgreSQL.
- Do not add Redis/Celery for v0.1.
- Do not execute uploaded project code.
- Keep every day end-to-end testable.
- If time gets tight, protect the scanner and report flow first.

## Day 1: Foundation

Status: Done

- Created project structure.
- Added GitHub README.
- Added internal day-to-day task file.
- Added local-first architecture docs.
- Added SQLite schema.
- Added FastAPI route stubs.
- Added scanner engine skeleton.
- Added first secret rules.
- Added basic Next.js pages.
- Verified Python compile.
- Verified rules JSON.
- Verified secret scanner smoke test.
- Initialized SQLite tables.

## Day 2: Backend Run And DB Startup

Status: Done

Goal: make the backend run cleanly as a local service.

Tasks:

- Initialized SQLite automatically on API startup.
- Added `python -m apps.api.cli` database initializer.
- Made `/health` return app name, version, and database status.
- Added typed response models for health, scan status, scan list, and upload acceptance.
- Improved upload endpoint response shape.
- Added basic backend error handling.
- Created local `.venv` and installed backend dependencies.
- Ran FastAPI locally and tested `/health`.

Done when:

- `uvicorn apps.api.main:app` starts with no errors.
- `GET /health` returns 200.
- SQLite tables exist after startup.

## Day 3: Upload Flow Skeleton

Status: Done

Goal: accept a ZIP upload and create real project/scan rows.

Tasks:

- Saved ZIP files into `uploads/{project_id}/`.
- Generated UUID project and scan IDs.
- Inserted project rows into SQLite.
- Inserted pending scan rows into SQLite.
- Returned `project_id` and `scan_id` to the frontend.
- Added `/scans/{scan_id}/status` backed by SQLite.
- Updated frontend upload API types.

Done when:

- Uploading a ZIP creates database rows.
- The frontend can display the returned scan ID.
- `/scans/{scan_id}/status` returns `pending` and progress.

## Day 4: Safe ZIP Extraction

Status: Done

Goal: safely extract uploaded projects.

Tasks:

- Blocked path traversal.
- Blocked executable file types.
- Blocked oversized files.
- Rejected symlink entries.
- Extracted into isolated `uploads/{project_id}/extracted/` folders.
- Counted files and total lines.
- Stored extraction metadata in SQLite project rows.
- Returned extraction metadata from upload response.

Done when:

- Safe ZIP extracts.
- Bad ZIP samples are rejected.
- Upload endpoint returns file count, total lines, and extracted path.

## Day 5: File Reader

Status: Done

Goal: build the normalized file tree.

Tasks:

- Read allowed text files.
- Skipped binary files.
- Skipped `node_modules`, `.git`, `.next`, `dist`, `build`, `venv`, `.venv`, and `__pycache__`.
- Stored file path, extension, content, size, line count, and truncation status.
- Added file tree summary helper.
- Connected upload flow to readable file tree counts.
- Added `python -m apps.api.cli file-tree <path>` smoke command.
- Verified sample project filtering.

Done when:

- A real project prints a clean file tree.
- Upload response counts readable source files, not ignored or binary files.

## Day 6: Language Detection

Status: Done

Goal: detect language and framework signals.

Tasks:

- Detected Python, JavaScript, TypeScript, and Node.js signals.
- Detected FastAPI, Django, Flask, Express, Next.js, React, Vue, NestJS, Docker, and env files.
- Saved primary language and frameworks to project metadata in SQLite.
- Returned detected language/frameworks from upload and scan status APIs.
- Added `python -m apps.api.cli detect-language <path>`.

Done when:

- Detection works on Python, Node, and mixed projects.
- Upload/status endpoints expose saved language metadata.

## Day 7: Scanner Engine

Status: Done

Goal: run scanner modules through one engine.

Tasks:

- Reused finalized Issue and Rule models.
- Hardened rule loading with missing-file handling, list validation, and duplicate rule ID checks.
- Added `load_all_rules()`.
- Called all scanner modules from one engine.
- Deduplicated scanner findings.
- Added `python -m apps.api.cli scan <path>` smoke command.

Done when:

- Engine runs with no scanner crashes.
- Scanner CLI prints issue summaries for a local project.

## Day 8: Secret Scanner

Status: Done

Goal: detect hardcoded credentials.

Tasks:

- Added 14 useful secret rules.
- Included API keys, AWS keys, JWTs, bearer tokens, passwords, DB URLs, private keys, Slack, GitHub, Stripe, Google, and SendGrid tokens.
- Returned exact file and line number.
- Added shared scanner issue helper for consistent findings.

Done when:

- Scanner finds injected test secrets correctly.
- Secret rules load and compile successfully.

## Day 9: Backend Scanner

Status: Done

Goal: detect risky backend configuration.

Tasks:

- Detected debug mode.
- Detected wildcard CORS.
- Detected weak application secret patterns.
- Detected open admin/debug route patterns.
- Detected insecure HTTP URLs in config.
- Added checks for insecure cookie settings, disabled CSRF signals, and wildcard Django allowed hosts.

Done when:

- Scanner catches known issues in a sample FastAPI app.

## Day 10: API Scanner

Status: Done

Goal: detect risky API code patterns.

Tasks:

- Detected FastAPI route decorators.
- Detected Express-style route handlers.
- Flagged raw SQL interpolation patterns.
- Flagged unsafe file upload patterns.
- Flagged missing validation signals where reasonable.
- Flagged missing auth guards, error handling, and write-route rate limits.

Done when:

- Scanner flags at least 3 realistic API issues.
- Scanner CLI finds API issues in a sample project.

## Day 11: Dependency Scanner

Status: Done in MVP completion batch

Goal: inspect project manifests.

Tasks:

- Parsed `package.json`.
- Parsed `requirements.txt`.
- Parsed Dockerfile.
- Detected missing npm lockfile, old Django/Flask patterns, `latest` images, `curl | bash`, exposed SSH port, and real-looking `.env.example` values.

Done when:

- Scanner reports dependency and Docker risks.

## Day 12: Score Engine

Status: Done in MVP completion batch

Goal: turn findings into useful scores.

Tasks:

- Calculated overall score.
- Calculated category scores.
- Counted critical issue totals.
- Saved score fields to SQLite.

Done when:

- A scan result has stable scores.

## Day 13: Scan Runner

Status: Done in MVP completion batch

Goal: connect upload, extraction, reading, scanning, scoring, and storage.

Tasks:

- Implemented local synchronous scan runner.
- Updated scan status from pending to running to complete/failed.
- Saved issues.
- Saved scores.
- Generated HTML report after completion.

Done when:

- Uploading a ZIP produces saved issues and scores.

## Day 14: Results API

Status: Done in MVP completion batch

Goal: expose scan results to the UI.

Tasks:

- Implemented `GET /scans`.
- Implemented `GET /scans/{id}`.
- Implemented issue filtering by severity/category.
- Returned project metadata, scores, issues, and report metadata.

Done when:

- API returns complete scan data.

## Day 15: Dashboard UI

Status: Basic done in MVP completion batch

Goal: show scan summary clearly.

Tasks:

- Shows summary cards.
- Shows recent scans.
- Shows issue counts.
- Shows scan status states.

Done when:

- Dashboard loads real API data.

## Day 16: Upload UI

Status: Basic done in MVP completion batch

Goal: make project upload feel polished.

Tasks:

- Added ZIP validation.
- Added loading state.
- Shows success/error messages.
- Shows completed scan score and issue count after upload.

Done when:

- User can upload and see scan result.

## Day 17: Report Page

Status: Basic done in MVP completion batch

Goal: show useful findings.

Tasks:

- Shows score summary.
- Shows issues from the API.
- Shows file and line references.
- Links to generated HTML report download.

Done when:

- Report page is useful for a real scan.

## Day 18: HTML Export

Status: Done in MVP completion batch

Goal: generate a local report file.

Tasks:

- Built report HTML template.
- Included summary, scores, metadata, issue counts, issues, and fixes.
- Saved to `reports/{scan_id}.html`.
- Added report metadata and download endpoint.

Done when:

- HTML report opens locally.

## MVP Completion Note

Status: Done

On June 30, 2026, the project was converted into a complete thin local MVP:

- ZIP upload
- safe extraction
- file reader
- language detection
- secret/backend/API/dependency scanning
- scoring
- SQLite persistence
- scan history/detail APIs
- basic dashboard/scans/report frontend
- offline HTML report generation

Remaining after the thin MVP, before final polish:

- PDF export
- delete scan cleanup
- advanced UI polish
- async/background scans
- lower-false-positive scanner tuning

Final v0.1 polish completed on July 1, 2026:

- Added PDF report export.
- Added scan deletion and local artifact cleanup.
- Added frontend PDF links and delete controls.
- Updated README and internal release notes.

## Day 19: PDF Export

Status: Done in final polish

Goal: add PDF output if stable.

Tasks:

- Chose a dependency-free local PDF writer for v0.1.
- Generated readable PDF summaries after completed scans.
- Stored PDF paths in the report record.
- Added backend PDF download endpoint.
- Added report page PDF download link.

Done when:

- PDF opens and is readable.

## Day 20: Scan History

Status: Done in final polish

Goal: manage past scans.

Tasks:

- Listed scan history from SQLite.
- Opened old reports from the scan table.
- Added scan delete API.
- Added scan history delete action in the frontend.
- Cleaned up related uploads and generated reports when deleting.

Done when:

- Scan history works end-to-end.

## Day 21: Error Handling

Status: Basic done in final polish

Goal: make failures understandable.

Tasks:

- Add upload errors.
- Add scan failure states.
- Added frontend delete failure state.
- Add API error shape.

Done when:

- Bad inputs fail cleanly.

## Day 22: UI Polish

Status: Basic done in final polish

Goal: make the app look professional.

Tasks:

- Improve layout.
- Add responsive behavior.
- Add loading skeletons.
- Add empty states.
- Improved report download actions.
- Improved scan history actions.

Done when:

- App feels usable and clean.

## Day 23: Rule Quality

Status: Basic done in MVP completion batch; ongoing after v0.1

Goal: reduce false positives and improve coverage.

Tasks:

- Add sample vulnerable projects.
- Test rule output.
- Tune patterns.
- Add confidence levels.

Done when:

- Findings are useful, not noisy.

## Day 24: Documentation

Status: Done in final polish

Goal: make setup and usage clear.

Tasks:

- Finish README.
- Finish architecture docs.
- Finish rules docs.
- Add known limitations.
- Document v0.1 limitations clearly.

Done when:

- A developer can run the project from docs.

## Day 25: v0.1 Release Test

Status: Done in final polish

Goal: ship a working local scanner.

Tasks:

- Verified backend Python compile.
- Verified frontend TypeScript and production build.
- Ran local API smoke test with a FastAPI sample ZIP.
- Verified scan completion, issue persistence, HTML report download, PDF report download, and delete cleanup.
- Fixed release blockers found during final checks.

Done when:

- CodeGuard OS v0.1 works end-to-end locally.

## Post v0.1: Upload Hardening And UI Upgrade

Status: Done

Tasks:

- Increased default ZIP upload limit for larger local scans.
- Added ZIP bomb protection with max extracted size, max file count, and compression ratio checks.
- Added upload limits API for the frontend.
- Added drag-and-drop upload box.
- Added selected file size preview.
- Added dark mode toggle.
- Kept implementation local-first with no external scanning service.
