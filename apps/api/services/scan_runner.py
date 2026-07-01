from __future__ import annotations

import logging
from pathlib import Path
import sys

from apps.api.config import settings
from apps.api.db.repositories import (
    complete_scan,
    create_report_record,
    fail_scan,
    get_scan_detail,
    save_issues,
    update_scan_status,
)
from apps.api.services.report_builder import build_html_report, build_pdf_report
from packages.scanner_core.engine import ScanEngine
from packages.scanner_core.score_engine import calculate_scores
from packages.shared.models import FileNode, LanguageInfo, ScoreResult


logger = logging.getLogger(__name__)


def get_rules_dir() -> Path:
    bundled_root = getattr(sys, "_MEIPASS", None)
    if bundled_root:
        return Path(bundled_root) / "packages" / "rules"
    return settings.root_dir / "packages" / "rules"


def run_local_scan(scan_id: str, files: list[FileNode], lang_info: LanguageInfo) -> ScoreResult:
    update_scan_status(scan_id, "running")
    try:
        engine = ScanEngine(get_rules_dir())
        issues = engine.run(files, lang_info)
        scores = calculate_scores(issues)
        save_issues(scan_id, issues)
        complete_scan(scan_id, scores)

        detail = get_scan_detail(scan_id)
        if detail is not None:
            html_path = build_html_report(detail, settings.report_dir)
            pdf_path = build_pdf_report(detail, settings.report_dir)
            create_report_record(scan_id, html_path, pdf_path)
        return scores
    except Exception as exc:
        logger.exception("Scanner failed for scan %s", scan_id)
        fail_scan(scan_id, str(exc))
        raise
