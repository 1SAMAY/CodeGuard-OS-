from __future__ import annotations

import re
from pathlib import Path

from packages.scanner_core.rule_loader import load_rules
from packages.scanner_core.scanners.common import file_matches_rule, issue_from_rule
from packages.shared.models import FileNode, Issue, LanguageInfo


def scan(files: list[FileNode], lang_info: LanguageInfo, rules_dir: Path) -> list[Issue]:
    issues: list[Issue] = []
    rules = load_rules(rules_dir, "backend.json")

    for rule in rules:
        pattern = re.compile(rule.pattern, re.IGNORECASE)
        for file in files:
            if not file_matches_rule(file, rule):
                continue
            for line_number, line in enumerate(file.content.splitlines(), start=1):
                if pattern.search(line):
                    issues.append(issue_from_rule(rule, file, line_number))

    return issues
