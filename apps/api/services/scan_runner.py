from __future__ import annotations

import logging
from pathlib import Path
import sys

from apps.api.config import settings
from apps.api.db.repositories import (
    complete_scan,
    create_report_record,
    fail_scan,
    get_project_analysis_data,
    get_scan_detail,
    save_analysis_results,
    save_project_health_score,
    save_issues,
    save_risk_heatmap,
    update_scan_status,
)
from apps.api.services.dead_code import detect_dead_code
from apps.api.services.dependency_graph import build_dependency_graph
from apps.api.services.duplicates import detect_duplicates
from apps.api.services.health_score import calculate_project_health_score
from apps.api.services.metrics import analyze_metrics
from apps.api.services.report_builder import build_html_report, build_pdf_report
from apps.api.services.risk_heatmap import build_risk_heatmap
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
            project_id = str(detail["project_id"])
            metrics_result = analyze_metrics(files)
            dead_code_findings = detect_dead_code(files)
            duplicate_findings = detect_duplicates(files)
            dependency_graph = build_dependency_graph(files)
            save_analysis_results(
                project_id=project_id,
                scan_id=scan_id,
                metrics_result=metrics_result,
                dead_code_findings=dead_code_findings,
                duplicate_findings=duplicate_findings,
                dependency_graph=dependency_graph,
            )
            analysis_data = get_project_analysis_data(project_id, scan_id=scan_id)
            if analysis_data is not None:
                health_score = calculate_project_health_score(analysis_data)
                risk_heatmap = build_risk_heatmap(analysis_data)
                save_project_health_score(project_id, scan_id, health_score)
                save_risk_heatmap(project_id, scan_id, risk_heatmap)
            html_path = build_html_report(detail, settings.report_dir)
            pdf_path = build_pdf_report(detail, settings.report_dir)
            create_report_record(scan_id, html_path, pdf_path)
        return scores
    except Exception as exc:
        logger.exception("Scanner failed for scan %s", scan_id)
        fail_scan(scan_id, str(exc))
        raise
