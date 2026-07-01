from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from apps.api.db.repositories import get_scan_detail
from apps.api.schemas import ReportResponse

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{scan_id}", response_model=ReportResponse)
def get_report(scan_id: str) -> ReportResponse:
    scan = get_scan_detail(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")
    report = scan.get("report")
    if report is None:
        raise HTTPException(status_code=404, detail=f"Report not found: {scan_id}")
    return ReportResponse(
        scan_id=scan_id,
        html_path=report.get("html_path"),
        pdf_path=report.get("pdf_path"),
        generated_at=report.get("generated_at"),
        download_url=f"/reports/{scan_id}/download",
        pdf_download_url=f"/reports/{scan_id}/download/pdf" if report.get("pdf_path") else None,
    )


@router.get("/{scan_id}/download")
def download_report(scan_id: str) -> FileResponse:
    scan = get_scan_detail(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")
    report = scan.get("report")
    if report is None or not report.get("html_path"):
        raise HTTPException(status_code=404, detail=f"Report not found: {scan_id}")
    html_path = Path(str(report["html_path"]))
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Report file is missing on disk.")
    return FileResponse(
        html_path,
        media_type="text/html",
        filename=f"codeguard-report-{scan_id}.html",
    )


@router.get("/{scan_id}/download/pdf")
def download_pdf_report(scan_id: str) -> FileResponse:
    scan = get_scan_detail(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail=f"Scan not found: {scan_id}")
    report = scan.get("report")
    if report is None or not report.get("pdf_path"):
        raise HTTPException(status_code=404, detail=f"PDF report not found: {scan_id}")
    pdf_path = Path(str(report["pdf_path"]))
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF report file is missing on disk.")
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"codeguard-report-{scan_id}.pdf",
    )
