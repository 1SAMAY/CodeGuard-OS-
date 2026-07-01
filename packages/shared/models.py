from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


Severity = Literal["critical", "high", "medium", "low", "info"]
Category = Literal["secret", "backend", "api", "dependency", "simulator"]
Confidence = Literal["high", "medium", "low"]


@dataclass(frozen=True)
class FileNode:
    filename: str
    relative_path: str
    extension: str
    size_bytes: int
    content: str
    line_count: int
    truncated: bool = False


@dataclass(frozen=True)
class LanguageInfo:
    primary_language: str
    frameworks: list[str] = field(default_factory=list)
    has_docker: bool = False
    has_dotenv: bool = False


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: Severity
    category: Category
    pattern: str
    file_types: list[str]
    message: str
    fix: str
    confidence: Confidence


@dataclass(frozen=True)
class Issue:
    rule_id: str
    title: str
    severity: Severity
    category: Category
    file_path: str
    line_number: int | None
    message: str
    fix_suggestion: str
    confidence: Confidence


@dataclass(frozen=True)
class ScoreResult:
    security_score: int
    secret_score: int
    backend_score: int
    api_score: int
    dependency_score: int
    total_issues: int
    critical_count: int
