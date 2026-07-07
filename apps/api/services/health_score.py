from __future__ import annotations


STATUS_EXCELLENT = "Excellent"
STATUS_GOOD = "Good"
STATUS_WARNING = "Warning"
STATUS_CRITICAL = "Critical"


def clamp_score(value: float) -> int:
    return max(0, min(100, round(value)))


def score_status(score: int) -> str:
    if score >= 90:
        return STATUS_EXCELLENT
    if score >= 75:
        return STATUS_GOOD
    if score >= 55:
        return STATUS_WARNING
    return STATUS_CRITICAL


def score_block(score: int, reasons: list[str]) -> dict[str, object]:
    return {
        "score": score,
        "status": score_status(score),
        "summary": "; ".join(reasons[:3]) if reasons else "No major risk signals found.",
    }


def severity_counts(issues: list[dict[str, object]]) -> dict[str, int]:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for issue in issues:
        severity = str(issue.get("severity", "info"))
        if severity in counts:
            counts[severity] += 1
    return counts


def count_large_files(files: list[dict[str, object]]) -> int:
    return sum(
        1
        for file_metric in files
        if int(file_metric.get("total_lines", 0)) >= 500 or int(file_metric.get("size_bytes", 0)) >= 150_000
    )


def calculate_project_health_score(analysis_data: dict[str, object]) -> dict[str, object]:
    scan = dict(analysis_data["scan"])
    metrics = dict(analysis_data["metrics"])
    dead_code = dict(analysis_data["dead_code"])
    duplicates = dict(analysis_data["duplicates"])
    dependency_graph = dict(analysis_data["dependency_graph"])

    security_issues = list(scan.get("issues", []))
    security_counts = severity_counts(security_issues)
    dead_count = len(list(dead_code.get("findings", [])))
    duplicate_findings = list(duplicates.get("findings", []))
    duplicate_groups = len({str(item.get("group_id", "")) for item in duplicate_findings if item.get("group_id")})
    project_metrics = dict(metrics.get("project", {}))
    file_metrics = list(metrics.get("files", []))
    large_file_count = count_large_files(file_metrics)
    circular_count = len(list(dependency_graph.get("cycles", [])))
    orphan_count = len(list(dependency_graph.get("orphan_files", [])))
    total_files = int(project_metrics.get("total_files", 0))
    code_lines = int(project_metrics.get("code_lines", 0))
    comment_lines = int(project_metrics.get("comment_lines", 0))
    comment_ratio = comment_lines / code_lines if code_lines else 0

    security_penalty = (
        security_counts["critical"] * 22
        + security_counts["high"] * 12
        + security_counts["medium"] * 5
        + security_counts["low"] * 2
        + security_counts["info"]
    )
    security_score = clamp_score(100 - security_penalty)
    security_reasons: list[str] = []
    if security_counts["critical"] or security_counts["high"]:
        security_reasons.append(
            f"{security_counts['critical']} critical and {security_counts['high']} high security findings."
        )
    if security_counts["medium"]:
        security_reasons.append(f"{security_counts['medium']} medium security findings need cleanup.")
    if not security_reasons:
        security_reasons.append("Security scanner found no high-impact issues.")

    quality_penalty = dead_count * 1.5 + duplicate_groups * 6 + large_file_count * 3
    if comment_ratio < 0.04 and code_lines > 300:
        quality_penalty += 5
    code_quality_score = clamp_score(100 - quality_penalty)
    quality_reasons: list[str] = []
    if dead_count:
        quality_reasons.append(f"{dead_count} dead-code findings reduce clarity.")
    if duplicate_groups:
        quality_reasons.append(f"{duplicate_groups} duplicate code groups add maintenance risk.")
    if large_file_count:
        quality_reasons.append(f"{large_file_count} large files may be hard to review.")
    if not quality_reasons:
        quality_reasons.append("Code quality signals look clean for this scan.")

    maintainability_penalty = circular_count * 12 + orphan_count * 3 + large_file_count * 4 + duplicate_groups * 3
    if total_files > 0 and code_lines / total_files > 350:
        maintainability_penalty += 5
    maintainability_score = clamp_score(100 - maintainability_penalty)
    maintainability_reasons: list[str] = []
    if circular_count:
        maintainability_reasons.append(f"{circular_count} circular dependency groups should be untangled.")
    if orphan_count:
        maintainability_reasons.append(f"{orphan_count} orphan files are not connected to the dependency graph.")
    if large_file_count:
        maintainability_reasons.append(f"{large_file_count} large files increase change risk.")
    if not maintainability_reasons:
        maintainability_reasons.append("Dependency and file-size signals look maintainable.")

    overall_score = clamp_score(security_score * 0.45 + code_quality_score * 0.3 + maintainability_score * 0.25)
    overall_reasons = [
        f"Weighted from security {security_score}, quality {code_quality_score}, maintainability {maintainability_score}.",
    ]
    if overall_score < 75:
        overall_reasons.append("Prioritize high-severity findings, circular dependencies, and duplication.")
    else:
        overall_reasons.append("Project health is acceptable for the current scan.")

    return {
        "project_id": analysis_data["project_id"],
        "scan_id": analysis_data["scan_id"],
        "security": score_block(security_score, security_reasons),
        "code_quality": score_block(code_quality_score, quality_reasons),
        "maintainability": score_block(maintainability_score, maintainability_reasons),
        "overall": score_block(overall_score, overall_reasons),
    }
