from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from apps.api.config import settings
from apps.api.db.repositories import delete_scan
from apps.api.db.repositories import get_scan_status as find_scan_status
from apps.api.db.repositories import get_scan_detail as find_scan_detail
from apps.api.db.repositories import list_scan_summaries
from apps.api.schemas import (
    DeleteScanResponse,
    IssueListResponse,
    ScanDetailResponse,
    ScanListResponse,
    ScanStatusResponse,
)


router = APIRouter(prefix="/scans", tags=["scans"])
PROGRESS_BY_STATUS = {
    "pending": 10,
    "running": 50,
    "complete": 100,
    "failed": 100,
}


def is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def remove_upload_artifacts(source_path: object) -> None:
    source = Path(str(source_path))
    project_dir = source.parent if source.name == "extracted" else source
    if is_inside(project_dir, settings.upload_dir):
        shutil.rmtree(project_dir, ignore_errors=True)


def remove_report_artifact(path_value: object | None) -> None:
    if not path_value:
        return
    report_path = Path(str(path_value))
    if is_inside(report_path, settings.report_dir):
        report_path.unlink(missing_ok=True)


@router.get("", response_model=ScanListResponse)
def list_scans() -> ScanListResponse:
    return ScanListResponse(scans=list_scan_summaries())


@router.get("/{scan_id}")
def get_scan(scan_id: str) -> ScanDetailResponse:
    scan = find_scan_detail(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")
    return ScanDetailResponse(**scan)


@router.get("/{scan_id}/status", response_model=ScanStatusResponse)
def get_scan_status(scan_id: str) -> ScanStatusResponse:
    scan = find_scan_status(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")

    status = scan["status"]
    return ScanStatusResponse(
        scan_id=scan["scan_id"],
        project_id=scan["project_id"],
        project_name=scan["project_name"],
        detected_language=scan["detected_lang"],
        detected_frameworks=json.loads(scan["detected_frameworks"]),
        status=status,
        progress=PROGRESS_BY_STATUS[status],
        started_at=scan["started_at"],
        completed_at=scan["completed_at"] or None,
        error_message=scan["error_message"] or None,
    )


@router.get("/{scan_id}/issues", response_model=IssueListResponse)
def get_scan_issues(
    scan_id: str,
    severity: str | None = Query(default=None),
    category: str | None = Query(default=None),
) -> IssueListResponse:
    scan = find_scan_detail(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")

    issues = list(scan["issues"])
    if severity:
        issues = [issue for issue in issues if issue["severity"] == severity]
    if category:
        issues = [issue for issue in issues if issue["category"] == category]
    return IssueListResponse(issues=issues)


@router.delete("/{scan_id}", response_model=DeleteScanResponse)
def remove_scan(scan_id: str) -> DeleteScanResponse:
    scan = delete_scan(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")

    report = scan.get("report") or {}
    remove_upload_artifacts(scan["source_path"])
    if isinstance(report, dict):
        remove_report_artifact(report.get("html_path"))
        remove_report_artifact(report.get("pdf_path"))

    return DeleteScanResponse(deleted=True, scan_id=scan_id)
