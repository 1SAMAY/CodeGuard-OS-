from __future__ import annotations

import json
from pathlib import Path

from packages.shared.models import Rule


def load_rules(rules_dir: Path, filename: str) -> list[Rule]:
    path = rules_dir / filename
    if not path.exists():
        return []
    raw_rules = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw_rules, list):
        raise ValueError(f"Rule file must contain a list: {path}")

    rules = [Rule(**rule) for rule in raw_rules]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for rule in rules:
        if rule.id in seen:
            duplicates.add(rule.id)
        seen.add(rule.id)
    if duplicates:
        raise ValueError(f"Duplicate rule ids in {path}: {', '.join(sorted(duplicates))}")
    return rules


def load_all_rules(rules_dir: Path) -> list[Rule]:
    rules: list[Rule] = []
    for filename in ("secrets.json", "backend.json", "api.json", "dependency.json"):
        rules.extend(load_rules(rules_dir, filename))
    return rules
