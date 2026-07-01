from __future__ import annotations

import json
from pathlib import Path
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
