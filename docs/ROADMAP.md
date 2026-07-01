# CodeGuard OS 25-Day Roadmap

Start date: June 24, 2026
Target v0.1 date: July 18, 2026

## Phase 1: Foundation

### Day 1: Project Foundation

- Create project structure.
- Define local-first architecture.
- Replace PostgreSQL with SQLite.
- Remove Redis/Celery from v0.1.
- Add README, env example, database schema, and initial stubs.

### Day 2: Backend Foundation

- Create FastAPI app.
- Add health endpoint.
- Add upload, scan, and report routers.
- Add SQLite connection helper.
- Add database initialization command.

### Day 3: Frontend Foundation

- Create Next.js app structure.
- Add dashboard, upload, scans, and report pages.
- Add API client.
- Add basic layout and navigation.

### Day 4: Local Scan Storage

- Implement SQLite tables.
- Add scan/project/issue/report persistence.
- Add simple local job status model.

### Day 5: End-To-End Skeleton

- Upload page calls API.
- API creates project and scan rows.
- Frontend can show scan status.
- No scanner logic required yet.

## Phase 2: Project Reading

### Day 6: Safe ZIP Upload

- Validate ZIP extension and size.
- Save upload with UUID filename.
- Reject path traversal, dangerous files, oversized files, and unsafe symlinks.

### Day 7: File Tree Reader

- Read allowed source files.
- Skip binary files and build folders.
- Preserve file path, extension, content, size, and line count.

### Day 8: Language Detection

- Detect Python, JavaScript, TypeScript, Node.js, FastAPI, Express, Django, Next.js, Docker, and env files.

### Day 9: Scanner Engine

- Create shared Issue type.
- Load JSON rules.
- Run scanners and collect issues.

## Phase 3: Scanner Rules

### Day 10: Secret Scanner

- Find API keys, JWT secrets, passwords, private keys, bearer tokens, and database URLs.

### Day 11: Backend Scanner

- Detect debug mode, wildcard CORS, weak JWT config, open admin/debug routes, HTTP config URLs, and missing secure settings.

### Day 12: API Scanner

- Detect raw SQL strings, unsafe file uploads, missing validation patterns, and missing auth checks.

### Day 13: Dependency And Docker Scanner

- Scan package.json, requirements.txt, Dockerfile, and .env.example.

### Day 14: Score Engine

- Calculate category and overall scores from severity weights.

## Phase 4: Reports And UI

### Day 15: Scan Results API

- Return scan summary, issues, score, and metadata.

### Day 16: Dashboard

- Show scores, recent scans, issue counts, and scan status.

### Day 17: Report Page

- Show critical issues, all issues, file breakdown, and fix suggestions.

### Day 18: HTML Report Export

- Generate local HTML reports.

### Day 19: PDF Export

- Convert report to PDF if local PDF tooling is stable.

### Day 20: Scan History

- List past scans, delete scans, and open reports.

## Phase 5: Hardening

### Day 21: Error Handling

- Add clean API errors, frontend error states, and scan failure handling.

### Day 22: UI Polish

- Improve responsiveness, tables, filters, loading states, and empty states.

### Day 23: Rule Quality

- Add realistic test fixtures and tune false positives.

### Day 24: Documentation

- Complete README, architecture docs, rules docs, and known limitations.

### Day 25: Release Test

- Fresh setup test.
- Scan three real project types.
- Verify reports.
- Fix release blockers.
- Tag v0.1.0.

## If Time Gets Tight

Keep:

- ZIP/folder scan
- secret scanner
- backend scanner
- report page
- HTML export
- SQLite history

Cut or delay:

- PDF polish
- local safe simulator
- Docker packaging
- advanced API scanner
