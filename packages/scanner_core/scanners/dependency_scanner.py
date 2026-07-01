from __future__ import annotations

import json
import re
from pathlib import Path

from packages.scanner_core.rule_loader import load_rules
from packages.scanner_core.scanners.common import issue_from_rule
from packages.shared.models import FileNode, Issue, LanguageInfo


LOCKFILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb"}
REAL_SECRET_RE = re.compile(r"^[A-Za-z0-9_./+=-]{20,}$")


def find_file(files: list[FileNode], filename: str) -> FileNode | None:
    filename = filename.lower()
    return next((file for file in files if file.filename.lower() == filename), None)


def has_any_file(files: list[FileNode], filenames: set[str]) -> bool:
    names = {file.filename.lower() for file in files}
    return bool(names.intersection({name.lower() for name in filenames}))


def requirement_line_matches(file: FileNode, package_name: str, old_major_pattern: str) -> int | None:
    pattern = re.compile(rf"^{package_name}\s*==\s*{old_major_pattern}", re.IGNORECASE)
    for line_number, line in enumerate(file.content.splitlines(), start=1):
        if pattern.search(line.strip()):
            return line_number
    return None


def docker_line_matches(file: FileNode, pattern: re.Pattern[str]) -> int | None:
    for line_number, line in enumerate(file.content.splitlines(), start=1):
        if pattern.search(line):
            return line_number
    return None


def env_example_secret_line(file: FileNode) -> int | None:
    for line_number, line in enumerate(file.content.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        _, value = stripped.split("=", 1)
        cleaned = value.strip().strip("'\"")
        placeholder_words = ("your_", "example", "placeholder", "changeme", "change_me", "dummy", "test")
        if any(word in cleaned.lower() for word in placeholder_words):
            continue
        if REAL_SECRET_RE.match(cleaned):
            return line_number
    return None


def scan(files: list[FileNode], lang_info: LanguageInfo, rules_dir: Path) -> list[Issue]:
    rules = {rule.id: rule for rule in load_rules(rules_dir, "dependency.json")}
    issues: list[Issue] = []

    package_json = find_file(files, "package.json")
    if package_json is not None and not has_any_file(files, LOCKFILES):
        issues.append(issue_from_rule(rules["DEP_001"], package_json, 1))

    requirements = find_file(files, "requirements.txt")
    if requirements is not None:
        django_line = requirement_line_matches(requirements, "django", r"1\.")
        if django_line is not None:
            issues.append(issue_from_rule(rules["DEP_002"], requirements, django_line))
        flask_line = requirement_line_matches(requirements, "flask", r"0\.")
        if flask_line is not None:
            issues.append(issue_from_rule(rules["DEP_003"], requirements, flask_line))

    dockerfile = find_file(files, "Dockerfile")
    if dockerfile is not None:
        latest_line = docker_line_matches(dockerfile, re.compile(r"^\s*FROM\s+\S+:latest\b", re.IGNORECASE))
        if latest_line is not None:
            issues.append(issue_from_rule(rules["DEP_004"], dockerfile, latest_line))
        curl_bash_line = docker_line_matches(
            dockerfile,
            re.compile(r"(curl|wget)[^\n|]*\|[^\n]*(bash|sh)", re.IGNORECASE),
        )
        if curl_bash_line is not None:
            issues.append(issue_from_rule(rules["DEP_005"], dockerfile, curl_bash_line))
        ssh_line = docker_line_matches(dockerfile, re.compile(r"^\s*EXPOSE\s+.*\b22\b", re.IGNORECASE))
        if ssh_line is not None:
            issues.append(issue_from_rule(rules["DEP_006"], dockerfile, ssh_line))

    env_example = find_file(files, ".env.example")
    if env_example is not None:
        secret_line = env_example_secret_line(env_example)
        if secret_line is not None:
            issues.append(issue_from_rule(rules["DEP_007"], env_example, secret_line))

    return issues
