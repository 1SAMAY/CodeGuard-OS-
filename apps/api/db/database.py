from __future__ import annotations

import sqlite3
from pathlib import Path

from apps.api.config import settings


SCHEMA_PATH = Path(__file__).with_name("schema.sql")
REQUIRED_TABLES = (
    "projects",
    "scans",
    "issues",
    "reports",
    "project_metrics",
    "file_metrics",
    "dead_code_findings",
    "duplicate_code_findings",
    "dependency_edges",
    "project_health_scores",
    "risk_heatmap_entries",
    "local_scan_jobs",
)


def get_connection() -> sqlite3.Connection:
    settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.sqlite_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.executescript(schema)


def list_tables() -> list[str]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
        ).fetchall()
    return [row["name"] for row in rows]


def get_database_health() -> dict[str, object]:
    try:
        tables = list_tables()
    except sqlite3.Error:
        return {
            "connected": False,
            "path": str(settings.sqlite_path),
            "tables": [],
            "missing_tables": list(REQUIRED_TABLES),
        }

    missing_tables = [table for table in REQUIRED_TABLES if table not in tables]
    return {
        "connected": True,
        "path": str(settings.sqlite_path),
        "tables": tables,
        "missing_tables": missing_tables,
    }
