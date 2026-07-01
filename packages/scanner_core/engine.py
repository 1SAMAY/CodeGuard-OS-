from __future__ import annotations

from pathlib import Path

from packages.scanner_core.lang_detector import detect_language
from packages.scanner_core.scanners import api_scanner, backend_scanner, dependency_scanner, secret_scanner
from packages.shared.models import FileNode, Issue, LanguageInfo


class ScanEngine:
    def __init__(self, rules_dir: Path) -> None:
        self.rules_dir = rules_dir

    def run(self, files: list[FileNode], lang_info: LanguageInfo | None = None) -> list[Issue]:
        detected = lang_info or detect_language(files)
        issues: list[Issue] = []
        issues.extend(secret_scanner.scan(files, self.rules_dir))
        issues.extend(backend_scanner.scan(files, detected, self.rules_dir))
        issues.extend(api_scanner.scan(files, detected, self.rules_dir))
        issues.extend(dependency_scanner.scan(files, detected, self.rules_dir))
        return self._deduplicate(issues)

    @staticmethod
    def _deduplicate(issues: list[Issue]) -> list[Issue]:
        seen: set[tuple[str, str, int | None, str]] = set()
        unique: list[Issue] = []
        for issue in issues:
            key = (issue.rule_id, issue.file_path, issue.line_number, issue.message)
            if key in seen:
                continue
            seen.add(key)
            unique.append(issue)
        return sorted(
            unique,
            key=lambda issue: (
                issue.file_path,
                issue.line_number or 0,
                issue.category,
                issue.rule_id,
            ),
        )
