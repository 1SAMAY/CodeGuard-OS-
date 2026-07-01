# Security Rules

Rules live in `packages/rules/` as JSON files. v0.1 starts with simple pattern-based rules, then improves accuracy over time.

## Rule Shape

```json
{
  "id": "SECRET_001",
  "title": "Hardcoded API key",
  "severity": "critical",
  "category": "secret",
  "pattern": "(api_key|apikey|API_KEY)\\s*=\\s*[A-Za-z0-9_-]{20,}",
  "file_types": [".py", ".js", ".ts", ".env"],
  "message": "An API key appears to be hardcoded in source code.",
  "fix": "Move this value into local environment configuration and load it at runtime.",
  "confidence": "medium"
}
```

## Severity Weights

| Severity | Score Penalty |
| --- | ---: |
| critical | 15 |
| high | 10 |
| medium | 5 |
| low | 2 |
| info | 0 |

## Current Rule Sets

- `secrets.json`: 14 credential, token, private key, and database URL patterns.
- `backend.json`: 8 backend config patterns covering CORS, debug mode, weak secrets, insecure URLs, cookies, CSRF, and allowed hosts.
- `api.json`: 6 API route heuristics covering raw SQL, validation, auth, error handling, uploads, and rate limiting.
- `dependency.json`: placeholder for dependency and Dockerfile risks.
