from __future__ import annotations

from collections import defaultdict

from packages.shared.models import Issue, ScoreResult


PENALTIES = {
    "critical": 15,
    "high": 10,
    "medium": 5,
    "low": 2,
    "info": 0,
}


def clamp_score(value: int) -> int:
    return max(0, min(100, value))


def calculate_scores(issues: list[Issue]) -> ScoreResult:
    category_penalties: dict[str, int] = defaultdict(int)
    total_penalty = 0

    for issue in issues:
        penalty = PENALTIES[issue.severity]
        total_penalty += penalty
        category_penalties[issue.category] += penalty

    return ScoreResult(
        security_score=clamp_score(100 - total_penalty),
        secret_score=clamp_score(100 - category_penalties["secret"]),
        backend_score=clamp_score(100 - category_penalties["backend"]),
        api_score=clamp_score(100 - category_penalties["api"]),
        dependency_score=clamp_score(100 - category_penalties["dependency"]),
        total_issues=len(issues),
        critical_count=sum(1 for issue in issues if issue.severity == "critical"),
    )
