from __future__ import annotations

from packages.shared.models import FileNode, Issue, Rule


def file_matches_rule(file: FileNode, rule: Rule) -> bool:
    if not rule.file_types:
        return True
    allowed = {item.lower() for item in rule.file_types}
    return file.extension.lower() in allowed or file.filename.lower() in allowed


def issue_from_rule(rule: Rule, file: FileNode, line_number: int | None) -> Issue:
    return Issue(
        rule_id=rule.id,
        title=rule.title,
        severity=rule.severity,
        category=rule.category,
        file_path=file.relative_path,
        line_number=line_number,
        message=rule.message,
        fix_suggestion=rule.fix,
        confidence=rule.confidence,
    )
