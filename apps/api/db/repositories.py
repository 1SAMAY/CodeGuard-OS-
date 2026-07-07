from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from datetime import UTC, datetime
from uuid import uuid4

from apps.api.db.database import get_connection
from packages.shared.models import Issue, ScoreResult


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def create_project_with_scan(
    *,
    project_id: str,
    scan_id: str,
    name: str,
    source_path: str,
    file_count: int,
    total_lines: int,
    detected_lang: str,
    detected_frameworks: list[str],
) -> dict[str, str]:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO projects (
              id, name, source_path, detected_lang, detected_frameworks,
              file_count, total_lines, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                name,
                source_path,
                detected_lang,
                json.dumps(detected_frameworks),
                file_count,
                total_lines,
                now,
            ),
        )
        connection.execute(
            """
            INSERT INTO scans (
              id, project_id, status, security_score, secret_score,
              backend_score, api_score, dependency_score, total_issues,
              critical_count, started_at, completed_at, error_message
            )
            VALUES (?, ?, 'pending', NULL, NULL, NULL, NULL, NULL, 0, 0, ?, NULL, NULL)
            """,
            (scan_id, project_id, now),
        )

    return {
        "project_id": project_id,
        "scan_id": scan_id,
        "status": "pending",
        "created_at": now,
    }


def list_scan_summaries() -> list[dict[str, str]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
              scans.id AS scan_id,
              scans.project_id,
              scans.status,
              scans.started_at,
              scans.total_issues,
              scans.critical_count,
              projects.detected_lang,
              projects.detected_frameworks,
              projects.name AS project_name
            FROM scans
            JOIN projects ON projects.id = scans.project_id
            ORDER BY scans.started_at DESC
            """
        ).fetchall()

    return [
        {
            "scan_id": row["scan_id"],
            "project_id": row["project_id"],
            "project_name": row["project_name"],
            "status": row["status"],
            "started_at": row["started_at"] or "",
            "total_issues": str(row["total_issues"]),
            "critical_count": str(row["critical_count"]),
            "detected_lang": row["detected_lang"] or "",
            "detected_frameworks": row["detected_frameworks"] or "[]",
        }
        for row in rows
    ]


def get_scan_status(scan_id: str) -> dict[str, str] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
              scans.id AS scan_id,
              scans.project_id,
              scans.status,
              scans.started_at,
              scans.completed_at,
              scans.error_message,
              projects.detected_lang,
              projects.detected_frameworks,
              projects.name AS project_name
            FROM scans
            JOIN projects ON projects.id = scans.project_id
            WHERE scans.id = ?
            """,
            (scan_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "scan_id": row["scan_id"],
        "project_id": row["project_id"],
        "project_name": row["project_name"],
        "status": row["status"],
        "started_at": row["started_at"] or "",
        "completed_at": row["completed_at"] or "",
        "error_message": row["error_message"] or "",
        "detected_lang": row["detected_lang"] or "",
        "detected_frameworks": row["detected_frameworks"] or "[]",
    }


def update_scan_status(scan_id: str, status: str, error_message: str | None = None) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE scans
            SET status = ?, error_message = ?
            WHERE id = ?
            """,
            (status, error_message, scan_id),
        )


def save_issues(scan_id: str, issues: list[Issue]) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute("DELETE FROM issues WHERE scan_id = ?", (scan_id,))
        connection.executemany(
            """
            INSERT INTO issues (
              id, scan_id, file_path, line_number, severity, category,
              rule_id, title, message, fix_suggestion, confidence, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    str(uuid4()),
                    scan_id,
                    issue.file_path,
                    issue.line_number,
                    issue.severity,
                    issue.category,
                    issue.rule_id,
                    issue.title,
                    issue.message,
                    issue.fix_suggestion,
                    issue.confidence,
                    now,
                )
                for issue in issues
            ],
        )


def complete_scan(scan_id: str, scores: ScoreResult) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE scans
            SET
              status = 'complete',
              security_score = ?,
              secret_score = ?,
              backend_score = ?,
              api_score = ?,
              dependency_score = ?,
              total_issues = ?,
              critical_count = ?,
              completed_at = ?,
              error_message = NULL
            WHERE id = ?
            """,
            (
                scores.security_score,
                scores.secret_score,
                scores.backend_score,
                scores.api_score,
                scores.dependency_score,
                scores.total_issues,
                scores.critical_count,
                now,
                scan_id,
            ),
        )


def fail_scan(scan_id: str, error_message: str) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE scans
            SET status = 'failed', completed_at = ?, error_message = ?
            WHERE id = ?
            """,
            (now, error_message, scan_id),
        )


def create_report_record(scan_id: str, html_path: Path, pdf_path: Path | None = None) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute("DELETE FROM reports WHERE scan_id = ?", (scan_id,))
        connection.execute(
            """
            INSERT INTO reports (id, scan_id, html_path, pdf_path, generated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (str(uuid4()), scan_id, str(html_path), str(pdf_path) if pdf_path else None, now),
        )


def latest_scan_id_for_project(project_id: str) -> str | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id
            FROM scans
            WHERE project_id = ?
            ORDER BY COALESCE(completed_at, started_at) DESC
            LIMIT 1
            """,
            (project_id,),
        ).fetchone()
    return str(row["id"]) if row else None


def save_analysis_results(
    *,
    project_id: str,
    scan_id: str,
    metrics_result: dict[str, object],
    dead_code_findings: list[dict[str, object]],
    duplicate_findings: list[dict[str, object]],
    dependency_graph: dict[str, object],
) -> None:
    now = utc_now_iso()
    project_metrics = dict(metrics_result.get("project", {}))
    largest_file = dict(project_metrics.get("largest_file") or {})
    smallest_file = dict(project_metrics.get("smallest_file") or {})
    file_metrics = list(metrics_result.get("files", []))
    dependency_edges = list(dependency_graph.get("edges", []))

    with get_connection() as connection:
        for table in (
            "project_metrics",
            "file_metrics",
            "dead_code_findings",
            "duplicate_code_findings",
            "dependency_edges",
        ):
            connection.execute(f"DELETE FROM {table} WHERE scan_id = ?", (scan_id,))

        connection.execute(
            """
            INSERT INTO project_metrics (
              id, project_id, scan_id, total_files, total_lines, blank_lines,
              comment_lines, code_lines, average_file_size, largest_file_path,
              largest_file_size, smallest_file_path, smallest_file_size, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                project_id,
                scan_id,
                int(project_metrics.get("total_files", 0)),
                int(project_metrics.get("total_lines", 0)),
                int(project_metrics.get("blank_lines", 0)),
                int(project_metrics.get("comment_lines", 0)),
                int(project_metrics.get("code_lines", 0)),
                float(project_metrics.get("average_file_size", 0)),
                largest_file.get("path") or "",
                int(largest_file.get("size_bytes", 0)),
                smallest_file.get("path") or "",
                int(smallest_file.get("size_bytes", 0)),
                now,
            ),
        )
        connection.executemany(
            """
            INSERT INTO file_metrics (
              id, project_id, scan_id, file_path, folder_path, extension,
              size_bytes, total_lines, blank_lines, comment_lines, code_lines, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    str(uuid4()),
                    project_id,
                    scan_id,
                    str(metric.get("file_path", "")),
                    str(metric.get("folder_path", "/")),
                    str(metric.get("extension", "")),
                    int(metric.get("size_bytes", 0)),
                    int(metric.get("total_lines", 0)),
                    int(metric.get("blank_lines", 0)),
                    int(metric.get("comment_lines", 0)),
                    int(metric.get("code_lines", 0)),
                    now,
                )
                for metric in file_metrics
            ],
        )
        connection.executemany(
            """
            INSERT INTO dead_code_findings (
              id, project_id, scan_id, file_path, line_number, finding_type,
              symbol, severity, message, suggestion, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    str(uuid4()),
                    project_id,
                    scan_id,
                    str(item.get("file_path", "")),
                    item.get("line_number"),
                    str(item.get("finding_type", "")),
                    str(item.get("symbol", "")),
                    str(item.get("severity", "info")),
                    str(item.get("message", "")),
                    str(item.get("suggestion", "")),
                    now,
                )
                for item in dead_code_findings
            ],
        )
        connection.executemany(
            """
            INSERT INTO duplicate_code_findings (
              id, project_id, scan_id, group_id, block_hash, file_path, start_line,
              end_line, line_count, severity, snippet, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    str(uuid4()),
                    project_id,
                    scan_id,
                    str(item.get("group_id", "")),
                    str(item.get("block_hash", "")),
                    str(item.get("file_path", "")),
                    int(item.get("start_line", 0)),
                    int(item.get("end_line", 0)),
                    int(item.get("line_count", 0)),
                    str(item.get("severity", "info")),
                    str(item.get("snippet", "")),
                    now,
                )
                for item in duplicate_findings
            ],
        )
        connection.executemany(
            """
            INSERT INTO dependency_edges (
              id, project_id, scan_id, source_path, target_path, import_name,
              line_number, dependency_type, is_circular, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    str(uuid4()),
                    project_id,
                    scan_id,
                    str(item.get("source_path", "")),
                    item.get("target_path"),
                    str(item.get("import_name", "")),
                    item.get("line_number"),
                    str(item.get("dependency_type", "external")),
                    1 if item.get("is_circular") else 0,
                    now,
                )
                for item in dependency_edges
            ],
        )


def get_project_metrics(project_id: str, scan_id: str | None = None) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    with get_connection() as connection:
        project = connection.execute(
            """
            SELECT *
            FROM project_metrics
            WHERE project_id = ? AND scan_id = ?
            """,
            (project_id, scan_id),
        ).fetchone()
        if project is None:
            return None

        files = connection.execute(
            """
            SELECT file_path, folder_path, extension, size_bytes, total_lines,
              blank_lines, comment_lines, code_lines
            FROM file_metrics
            WHERE project_id = ? AND scan_id = ?
            ORDER BY file_path
            """,
            (project_id, scan_id),
        ).fetchall()

    project_dict = dict(project)
    project_dict["largest_file"] = {
        "path": project_dict.pop("largest_file_path") or "",
        "size_bytes": project_dict.pop("largest_file_size") or 0,
    }
    project_dict["smallest_file"] = {
        "path": project_dict.pop("smallest_file_path") or "",
        "size_bytes": project_dict.pop("smallest_file_size") or 0,
    }
    file_dicts = [dict(row) for row in files]
    folders: dict[str, dict[str, int]] = {}
    for file_row in file_dicts:
        for folder_path in metric_folder_paths(str(file_row["file_path"])):
            folders.setdefault(folder_path, {"size_bytes": 0, "file_count": 0})
            folders[folder_path]["size_bytes"] += int(file_row["size_bytes"])
            folders[folder_path]["file_count"] += 1

    return {
        "project_id": project_id,
        "scan_id": scan_id,
        "project": project_dict,
        "files": file_dicts,
        "folder_sizes": [
            {"folder_path": path, **values}
            for path, values in sorted(folders.items(), key=lambda item: item[0])
        ],
    }


def normalize_file_type(file_type: str | None) -> str | None:
    if not file_type or file_type == "all":
        return None
    cleaned = file_type.lower().strip()
    return cleaned if cleaned.startswith(".") else f".{cleaned}"


def metric_folder_paths(relative_path: str) -> list[str]:
    parent = PurePosixPath(relative_path).parent
    if str(parent) == ".":
        return ["/"]

    parts = parent.parts
    paths = ["/"]
    for index in range(1, len(parts) + 1):
        paths.append("/".join(parts[:index]))
    return paths


def get_dead_code_findings(
    project_id: str,
    *,
    scan_id: str | None = None,
    severity: str | None = None,
    file_type: str | None = None,
) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    clauses = ["project_id = ?", "scan_id = ?"]
    params: list[object] = [project_id, scan_id]
    if severity and severity != "all":
        clauses.append("severity = ?")
        params.append(severity)
    extension = normalize_file_type(file_type)
    if extension:
        clauses.append("LOWER(file_path) LIKE ?")
        params.append(f"%{extension}")

    with get_connection() as connection:
        rows = connection.execute(
            f"""
            SELECT id, file_path, line_number, finding_type, symbol, severity,
              message, suggestion, created_at
            FROM dead_code_findings
            WHERE {' AND '.join(clauses)}
            ORDER BY
              CASE severity
                WHEN 'critical' THEN 0
                WHEN 'high' THEN 1
                WHEN 'medium' THEN 2
                WHEN 'low' THEN 3
                ELSE 4
              END,
              file_path,
              COALESCE(line_number, 0)
            """,
            tuple(params),
        ).fetchall()

    return {"project_id": project_id, "scan_id": scan_id, "findings": [dict(row) for row in rows]}


def get_duplicate_code_findings(
    project_id: str,
    *,
    scan_id: str | None = None,
    severity: str | None = None,
    file_type: str | None = None,
) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    clauses = ["project_id = ?", "scan_id = ?"]
    params: list[object] = [project_id, scan_id]
    if severity and severity != "all":
        clauses.append("severity = ?")
        params.append(severity)
    extension = normalize_file_type(file_type)
    if extension:
        clauses.append("LOWER(file_path) LIKE ?")
        params.append(f"%{extension}")

    with get_connection() as connection:
        rows = connection.execute(
            f"""
            SELECT id, group_id, block_hash, file_path, start_line, end_line,
              line_count, severity, snippet, created_at
            FROM duplicate_code_findings
            WHERE {' AND '.join(clauses)}
            ORDER BY group_id, file_path, start_line
            """,
            tuple(params),
        ).fetchall()

    return {"project_id": project_id, "scan_id": scan_id, "findings": [dict(row) for row in rows]}


def dependency_cycles(edges: list[dict[str, object]]) -> list[dict[str, object]]:
    adjacency: dict[str, set[str]] = {}
    for edge in edges:
        if edge.get("is_circular") and edge.get("target_path"):
            source = str(edge["source_path"])
            target = str(edge["target_path"])
            adjacency.setdefault(source, set()).add(target)

    cycles: list[dict[str, object]] = []
    seen: set[frozenset[str]] = set()
    for source, targets in adjacency.items():
        group = {source, *targets}
        expanded = True
        while expanded:
            expanded = False
            for node in list(group):
                for target in adjacency.get(node, set()):
                    if target not in group:
                        group.add(target)
                        expanded = True
        key = frozenset(group)
        if key not in seen:
            seen.add(key)
            cycles.append({"files": sorted(group)})
    return cycles


def get_dependency_graph(project_id: str, scan_id: str | None = None) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    with get_connection() as connection:
        file_rows = connection.execute(
            """
            SELECT file_path
            FROM file_metrics
            WHERE project_id = ? AND scan_id = ?
              AND extension IN ('.py', '.js', '.jsx', '.ts', '.tsx')
            ORDER BY file_path
            """,
            (project_id, scan_id),
        ).fetchall()
        edge_rows = connection.execute(
            """
            SELECT id, source_path, target_path, import_name, line_number,
              dependency_type, is_circular, created_at
            FROM dependency_edges
            WHERE project_id = ? AND scan_id = ?
            ORDER BY source_path, COALESCE(line_number, 0), import_name
            """,
            (project_id, scan_id),
        ).fetchall()

    edges = [dict(row) for row in edge_rows]
    file_paths = [str(row["file_path"]) for row in file_rows]
    incoming = {path: 0 for path in file_paths}
    outgoing = {path: 0 for path in file_paths}
    for edge in edges:
        source = str(edge["source_path"])
        target = edge.get("target_path")
        if edge.get("dependency_type") == "local" and isinstance(target, str):
            outgoing[source] = outgoing.get(source, 0) + 1
            incoming[target] = incoming.get(target, 0) + 1

    orphan_files = sorted(path for path in file_paths if incoming.get(path, 0) == 0 and outgoing.get(path, 0) == 0)
    nodes = [
        {
            "file_path": path,
            "incoming_count": incoming.get(path, 0),
            "outgoing_count": outgoing.get(path, 0),
            "orphan": path in set(orphan_files),
        }
        for path in file_paths
    ]
    return {
        "project_id": project_id,
        "scan_id": scan_id,
        "nodes": nodes,
        "edges": edges,
        "cycles": dependency_cycles(edges),
        "orphan_files": orphan_files,
    }


def get_analysis_summary(project_id: str) -> dict[str, object] | None:
    metrics = get_project_metrics(project_id)
    if metrics is None:
        return None
    dead_code = get_dead_code_findings(project_id)
    duplicates = get_duplicate_code_findings(project_id)
    graph = get_dependency_graph(project_id)

    dead_findings = list(dead_code["findings"]) if dead_code else []
    duplicate_findings = list(duplicates["findings"]) if duplicates else []
    edges = list(graph["edges"]) if graph else []
    cycles = list(graph["cycles"]) if graph else []
    orphan_files = list(graph["orphan_files"]) if graph else []

    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for item in dead_findings + duplicate_findings:
        severity = str(item.get("severity", "info"))
        if severity in severity_counts:
            severity_counts[severity] += 1

    return {
        "project_id": project_id,
        "scan_id": metrics["scan_id"],
        "total_files": metrics["project"]["total_files"],
        "total_lines": metrics["project"]["total_lines"],
        "code_lines": metrics["project"]["code_lines"],
        "dead_code_count": len(dead_findings),
        "duplicate_count": len(duplicate_findings),
        "dependency_edge_count": len(edges),
        "circular_dependency_count": len(cycles),
        "orphan_file_count": len(orphan_files),
        "severity_counts": severity_counts,
    }


def get_project_analysis_data(project_id: str, scan_id: str | None = None) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    scan = get_scan_detail(scan_id)
    metrics = get_project_metrics(project_id, scan_id=scan_id)
    dead_code = get_dead_code_findings(project_id, scan_id=scan_id)
    duplicates = get_duplicate_code_findings(project_id, scan_id=scan_id)
    dependency_graph = get_dependency_graph(project_id, scan_id=scan_id)
    if scan is None or metrics is None or dead_code is None or duplicates is None or dependency_graph is None:
        return None

    return {
        "project_id": project_id,
        "scan_id": scan_id,
        "scan": scan,
        "metrics": metrics,
        "dead_code": dead_code,
        "duplicates": duplicates,
        "dependency_graph": dependency_graph,
    }


def save_project_health_score(project_id: str, scan_id: str, health_score: dict[str, object]) -> None:
    now = utc_now_iso()
    security = dict(health_score.get("security", {}))
    code_quality = dict(health_score.get("code_quality", {}))
    maintainability = dict(health_score.get("maintainability", {}))
    overall = dict(health_score.get("overall", {}))

    with get_connection() as connection:
        connection.execute("DELETE FROM project_health_scores WHERE scan_id = ?", (scan_id,))
        connection.execute(
            """
            INSERT INTO project_health_scores (
              id, project_id, scan_id, security_score, security_status, security_summary,
              code_quality_score, code_quality_status, code_quality_summary,
              maintainability_score, maintainability_status, maintainability_summary,
              overall_score, overall_status, overall_summary, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                project_id,
                scan_id,
                int(security.get("score", 0)),
                str(security.get("status", "Critical")),
                str(security.get("summary", "")),
                int(code_quality.get("score", 0)),
                str(code_quality.get("status", "Critical")),
                str(code_quality.get("summary", "")),
                int(maintainability.get("score", 0)),
                str(maintainability.get("status", "Critical")),
                str(maintainability.get("summary", "")),
                int(overall.get("score", 0)),
                str(overall.get("status", "Critical")),
                str(overall.get("summary", "")),
                now,
            ),
        )


def get_project_health_score(project_id: str, scan_id: str | None = None) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM project_health_scores
            WHERE project_id = ? AND scan_id = ?
            """,
            (project_id, scan_id),
        ).fetchone()

    if row is None:
        return None

    return {
        "project_id": project_id,
        "scan_id": scan_id,
        "security": {
            "score": row["security_score"],
            "status": row["security_status"],
            "summary": row["security_summary"],
        },
        "code_quality": {
            "score": row["code_quality_score"],
            "status": row["code_quality_status"],
            "summary": row["code_quality_summary"],
        },
        "maintainability": {
            "score": row["maintainability_score"],
            "status": row["maintainability_status"],
            "summary": row["maintainability_summary"],
        },
        "overall": {
            "score": row["overall_score"],
            "status": row["overall_status"],
            "summary": row["overall_summary"],
        },
        "created_at": row["created_at"],
    }


def save_risk_heatmap(project_id: str, scan_id: str, heatmap: dict[str, object]) -> None:
    now = utc_now_iso()
    entries = list(heatmap.get("folder_entries", [])) + list(heatmap.get("file_entries", []))

    with get_connection() as connection:
        connection.execute("DELETE FROM risk_heatmap_entries WHERE scan_id = ?", (scan_id,))
        connection.executemany(
            """
            INSERT INTO risk_heatmap_entries (
              id, project_id, scan_id, entry_type, path, issue_count,
              critical_count, high_count, medium_count, low_count, info_count,
              dead_code_count, duplicate_count, size_bytes, total_lines,
              security_issue_density, risk_score, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    str(uuid4()),
                    project_id,
                    scan_id,
                    str(entry.get("entry_type", "")),
                    str(entry.get("path", "")),
                    int(entry.get("issue_count", 0)),
                    int(entry.get("critical_count", 0)),
                    int(entry.get("high_count", 0)),
                    int(entry.get("medium_count", 0)),
                    int(entry.get("low_count", 0)),
                    int(entry.get("info_count", 0)),
                    int(entry.get("dead_code_count", 0)),
                    int(entry.get("duplicate_count", 0)),
                    int(entry.get("size_bytes", 0)),
                    int(entry.get("total_lines", 0)),
                    float(entry.get("security_issue_density", 0)),
                    int(entry.get("risk_score", 0)),
                    now,
                )
                for entry in entries
            ],
        )


def get_saved_risk_heatmap(project_id: str, scan_id: str | None = None) -> dict[str, object] | None:
    scan_id = scan_id or latest_scan_id_for_project(project_id)
    if scan_id is None:
        return None

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT entry_type, path, issue_count, critical_count, high_count, medium_count,
              low_count, info_count, dead_code_count, duplicate_count, size_bytes,
              total_lines, security_issue_density, risk_score, created_at
            FROM risk_heatmap_entries
            WHERE project_id = ? AND scan_id = ?
            ORDER BY risk_score DESC, path
            """,
            (project_id, scan_id),
        ).fetchall()

    if not rows:
        return None

    entries = [dict(row) for row in rows]
    return {
        "project_id": project_id,
        "scan_id": scan_id,
        "folder_entries": [entry for entry in entries if entry["entry_type"] == "folder"],
        "file_entries": [entry for entry in entries if entry["entry_type"] == "file"],
        "issues": [],
    }


def create_local_scan_job(job_id: str, project_id: str, scan_id: str, folder_path: str) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO local_scan_jobs (
              id, project_id, scan_id, folder_path, status, file_count,
              total_lines, error_message, created_at, completed_at
            )
            VALUES (?, ?, ?, ?, 'running', 0, 0, NULL, ?, NULL)
            """,
            (job_id, project_id, scan_id, folder_path, now),
        )


def complete_local_scan_job(job_id: str, file_count: int, total_lines: int) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE local_scan_jobs
            SET status = 'complete', file_count = ?, total_lines = ?,
              error_message = NULL, completed_at = ?
            WHERE id = ?
            """,
            (file_count, total_lines, now, job_id),
        )


def fail_local_scan_job(job_id: str, error_message: str) -> None:
    now = utc_now_iso()
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE local_scan_jobs
            SET status = 'failed', error_message = ?, completed_at = ?
            WHERE id = ?
            """,
            (error_message, now, job_id),
        )


def get_scan_detail(scan_id: str) -> dict[str, object] | None:
    with get_connection() as connection:
        scan = connection.execute(
            """
            SELECT
              scans.id AS scan_id,
              scans.project_id,
              scans.status,
              scans.security_score,
              scans.secret_score,
              scans.backend_score,
              scans.api_score,
              scans.dependency_score,
              scans.total_issues,
              scans.critical_count,
              scans.started_at,
              scans.completed_at,
              scans.error_message,
              projects.name AS project_name,
              projects.source_path,
              projects.detected_lang,
              projects.detected_frameworks,
              projects.file_count,
              projects.total_lines
            FROM scans
            JOIN projects ON projects.id = scans.project_id
            WHERE scans.id = ?
            """,
            (scan_id,),
        ).fetchone()
        if scan is None:
            return None

        issue_rows = connection.execute(
            """
            SELECT
              id, file_path, line_number, severity, category, rule_id,
              title, message, fix_suggestion, confidence, created_at
            FROM issues
            WHERE scan_id = ?
            ORDER BY
              CASE severity
                WHEN 'critical' THEN 0
                WHEN 'high' THEN 1
                WHEN 'medium' THEN 2
                WHEN 'low' THEN 3
                ELSE 4
              END,
              file_path,
              COALESCE(line_number, 0)
            """,
            (scan_id,),
        ).fetchall()
        report = connection.execute(
            """
            SELECT html_path, pdf_path, generated_at
            FROM reports
            WHERE scan_id = ?
            """,
            (scan_id,),
        ).fetchone()

    return {
        "scan_id": scan["scan_id"],
        "project_id": scan["project_id"],
        "project_name": scan["project_name"],
        "source_path": scan["source_path"],
        "status": scan["status"],
        "detected_language": scan["detected_lang"] or "",
        "detected_frameworks": json.loads(scan["detected_frameworks"] or "[]"),
        "file_count": scan["file_count"],
        "total_lines": scan["total_lines"],
        "security_score": scan["security_score"],
        "secret_score": scan["secret_score"],
        "backend_score": scan["backend_score"],
        "api_score": scan["api_score"],
        "dependency_score": scan["dependency_score"],
        "total_issues": scan["total_issues"],
        "critical_count": scan["critical_count"],
        "started_at": scan["started_at"] or "",
        "completed_at": scan["completed_at"] or "",
        "error_message": scan["error_message"] or "",
        "issues": [dict(row) for row in issue_rows],
        "report": dict(report) if report else None,
    }


def delete_scan(scan_id: str) -> dict[str, object] | None:
    detail = get_scan_detail(scan_id)
    if detail is None:
        return None

    project_id = str(detail["project_id"])
    with get_connection() as connection:
        connection.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
        remaining = connection.execute(
            "SELECT COUNT(*) AS scan_count FROM scans WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        if remaining is not None and remaining["scan_count"] == 0:
            connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    return detail
