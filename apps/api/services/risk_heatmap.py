from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath


SEVERITY_WEIGHTS = {
    "critical": 14,
    "high": 10,
    "medium": 5,
    "low": 2,
    "info": 1,
}
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def folder_path_for_file(file_path: str) -> str:
    parent = PurePosixPath(file_path).parent
    return "/" if str(parent) == "." else parent.as_posix()


def folder_paths(file_path: str) -> list[str]:
    folder = folder_path_for_file(file_path)
    if folder == "/":
        return ["/"]
    parts = PurePosixPath(folder).parts
    paths = ["/"]
    for index in range(1, len(parts) + 1):
        paths.append("/".join(parts[:index]))
    return paths


def blank_entry(entry_type: str, path: str) -> dict[str, object]:
    return {
        "entry_type": entry_type,
        "path": path,
        "issue_count": 0,
        "critical_count": 0,
        "high_count": 0,
        "medium_count": 0,
        "low_count": 0,
        "info_count": 0,
        "dead_code_count": 0,
        "duplicate_count": 0,
        "size_bytes": 0,
        "total_lines": 0,
        "security_issue_density": 0,
        "risk_score": 0,
    }


def add_issue(entry: dict[str, object], issue: dict[str, object]) -> None:
    severity = str(issue.get("severity", "info"))
    if severity not in SEVERITY_WEIGHTS:
        severity = "info"
    entry["issue_count"] = int(entry["issue_count"]) + 1
    entry[f"{severity}_count"] = int(entry[f"{severity}_count"]) + 1
    if issue.get("source") == "dead_code":
        entry["dead_code_count"] = int(entry["dead_code_count"]) + 1
    elif issue.get("source") == "duplicate_code":
        entry["duplicate_count"] = int(entry["duplicate_count"]) + 1


def risk_score(entry: dict[str, object], security_issue_count: int) -> int:
    severity_score = sum(
        int(entry[f"{severity}_count"]) * weight
        for severity, weight in SEVERITY_WEIGHTS.items()
    )
    quality_score = int(entry["dead_code_count"]) * 2 + int(entry["duplicate_count"]) * 3
    size_score = min(18, int(entry["size_bytes"]) / 180_000 * 8 + int(entry["total_lines"]) / 800 * 8)
    density = security_issue_count / max(int(entry["total_lines"]), 1) * 1000
    density_score = min(20, density * 2)
    entry["security_issue_density"] = round(density, 2)
    return max(0, min(100, round(severity_score + quality_score + size_score + density_score)))


def issue_detail(
    *,
    source: str,
    file_path: str,
    severity: str,
    message: str,
    line_number: object | None = None,
    title: str = "",
) -> dict[str, object]:
    return {
        "source": source,
        "folder_path": folder_path_for_file(file_path),
        "file_path": file_path,
        "line_number": line_number,
        "severity": severity,
        "title": title,
        "message": message,
    }


def collect_issue_details(analysis_data: dict[str, object], severity_filter: str | None = None) -> list[dict[str, object]]:
    scan = dict(analysis_data["scan"])
    dead_code = dict(analysis_data["dead_code"])
    duplicates = dict(analysis_data["duplicates"])
    details: list[dict[str, object]] = []

    for issue in list(scan.get("issues", [])):
        severity = str(issue.get("severity", "info"))
        if severity_filter and severity != severity_filter:
            continue
        details.append(
            issue_detail(
                source="security",
                file_path=str(issue.get("file_path", "")),
                line_number=issue.get("line_number"),
                severity=severity,
                title=str(issue.get("title", "")),
                message=str(issue.get("message", "")),
            )
        )

    for finding in list(dead_code.get("findings", [])):
        severity = str(finding.get("severity", "info"))
        if severity_filter and severity != severity_filter:
            continue
        details.append(
            issue_detail(
                source="dead_code",
                file_path=str(finding.get("file_path", "")),
                line_number=finding.get("line_number"),
                severity=severity,
                title=str(finding.get("finding_type", "dead code")).replace("_", " "),
                message=str(finding.get("message", "")),
            )
        )

    for finding in list(duplicates.get("findings", [])):
        severity = str(finding.get("severity", "info"))
        if severity_filter and severity != severity_filter:
            continue
        details.append(
            issue_detail(
                source="duplicate_code",
                file_path=str(finding.get("file_path", "")),
                line_number=finding.get("start_line"),
                severity=severity,
                title=str(finding.get("group_id", "duplicate code")),
                message=f"Duplicate block from lines {finding.get('start_line')} to {finding.get('end_line')}.",
            )
        )

    return sorted(
        details,
        key=lambda item: (
            SEVERITY_ORDER.get(str(item.get("severity", "info")), 4),
            str(item.get("folder_path", "")),
            str(item.get("file_path", "")),
            int(item.get("line_number") or 0),
        ),
    )


def build_risk_heatmap(analysis_data: dict[str, object], severity_filter: str | None = None) -> dict[str, object]:
    metrics = dict(analysis_data["metrics"])
    file_metrics = list(metrics.get("files", []))
    issues = collect_issue_details(analysis_data, severity_filter=severity_filter)

    file_entries: dict[str, dict[str, object]] = {}
    folder_entries: dict[str, dict[str, object]] = defaultdict(lambda: blank_entry("folder", ""))
    security_counts_by_file: dict[str, int] = defaultdict(int)
    security_counts_by_folder: dict[str, int] = defaultdict(int)

    for file_metric in file_metrics:
        path = str(file_metric.get("file_path", ""))
        file_entries[path] = blank_entry("file", path)
        file_entries[path]["size_bytes"] = int(file_metric.get("size_bytes", 0))
        file_entries[path]["total_lines"] = int(file_metric.get("total_lines", 0))
        for folder in folder_paths(path):
            folder_entry = folder_entries[folder]
            folder_entry["entry_type"] = "folder"
            folder_entry["path"] = folder
            folder_entry["size_bytes"] = int(folder_entry["size_bytes"]) + int(file_metric.get("size_bytes", 0))
            folder_entry["total_lines"] = int(folder_entry["total_lines"]) + int(file_metric.get("total_lines", 0))

    for issue in issues:
        file_path = str(issue.get("file_path", ""))
        if not file_path:
            continue
        file_entry = file_entries.setdefault(file_path, blank_entry("file", file_path))
        add_issue(file_entry, issue)
        if issue.get("source") == "security":
            security_counts_by_file[file_path] += 1

        for folder in folder_paths(file_path):
            folder_entry = folder_entries[folder]
            folder_entry["entry_type"] = "folder"
            folder_entry["path"] = folder
            add_issue(folder_entry, issue)
            if issue.get("source") == "security":
                security_counts_by_folder[folder] += 1

    file_list = []
    for path, entry in file_entries.items():
        entry["risk_score"] = risk_score(entry, security_counts_by_file[path])
        file_list.append(entry)

    folder_list = []
    for path, entry in folder_entries.items():
        entry["path"] = path
        entry["risk_score"] = risk_score(entry, security_counts_by_folder[path])
        folder_list.append(entry)

    file_list.sort(key=lambda item: (-int(item["risk_score"]), str(item["path"])))
    folder_list.sort(key=lambda item: (-int(item["risk_score"]), str(item["path"])))

    return {
        "project_id": analysis_data["project_id"],
        "scan_id": analysis_data["scan_id"],
        "severity_filter": severity_filter or "all",
        "folder_entries": folder_list,
        "file_entries": file_list,
        "issues": issues,
    }
