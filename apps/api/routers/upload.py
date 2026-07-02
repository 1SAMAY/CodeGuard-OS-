from __future__ import annotations

import logging
from pathlib import Path
import shutil
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from apps.api.config import settings
from apps.api.db.repositories import create_project_with_scan
from apps.api.schemas import UploadAcceptedResponse, UploadLimitsResponse
from apps.api.services.extractor import ExtractionError, safe_extract
from apps.api.services.scan_runner import run_local_scan
from packages.scanner_core.file_reader import read_project_files, summarize_file_tree
from packages.scanner_core.lang_detector import detect_language


router = APIRouter(prefix="/upload", tags=["upload"])
CHUNK_SIZE = 1024 * 1024
logger = logging.getLogger(__name__)


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name.strip()
    safe = "".join(char if char.isalnum() or char in "._-" else "_" for char in name)
    return safe or "project.zip"


async def save_upload_file(file: UploadFile, destination: Path, max_bytes: int) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    bytes_written = 0

    with destination.open("wb") as output:
        while chunk := await file.read(CHUNK_SIZE):
            bytes_written += len(chunk)
            if bytes_written > max_bytes:
                output.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="Upload exceeds the configured size limit.")
            output.write(chunk)

    return bytes_written


@router.get("/limits", response_model=UploadLimitsResponse)
def get_upload_limits() -> UploadLimitsResponse:
    return UploadLimitsResponse(
        max_upload_mb=settings.max_upload_mb,
        max_file_mb=settings.max_file_mb,
        max_extracted_mb=settings.max_extracted_mb,
        max_zip_file_count=settings.max_zip_file_count,
        max_zip_compression_ratio=settings.max_zip_compression_ratio,
    )


@router.post("", response_model=UploadAcceptedResponse)
async def upload_project(file: UploadFile = File(...)) -> UploadAcceptedResponse:
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip uploads are supported in v0.1.")

    project_id = str(uuid4())
    scan_id = str(uuid4())
    filename = sanitize_filename(file.filename)
    project_dir = settings.upload_dir / project_id
    upload_path = project_dir / filename
    extract_dir = settings.cache_dir / "extractions" / project_id
    max_bytes = settings.max_upload_mb * 1024 * 1024
    max_file_bytes = settings.max_file_mb * 1024 * 1024
    max_total_bytes = settings.max_extracted_mb * 1024 * 1024

    await save_upload_file(file, upload_path, max_bytes)
    try:
        extraction = safe_extract(
            upload_path,
            extract_dir,
            max_file_bytes=max_file_bytes,
            max_total_bytes=max_total_bytes,
            max_file_count=settings.max_zip_file_count,
            max_compression_ratio=settings.max_zip_compression_ratio,
        )
    except ExtractionError as exc:
        shutil.rmtree(project_dir, ignore_errors=True)
        shutil.rmtree(extract_dir, ignore_errors=True)
        logger.warning("Upload extraction failed for %s: %s", filename, exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        file_nodes = read_project_files(
            extraction.extract_dir,
            max_lines_per_file=settings.max_lines_per_file,
            max_file_bytes=max_file_bytes,
        )
        file_summary = summarize_file_tree(file_nodes)
        if file_summary["file_count"] == 0:
            shutil.rmtree(project_dir, ignore_errors=True)
            raise HTTPException(status_code=400, detail="ZIP does not contain any readable source files.")
        lang_info = detect_language(file_nodes)

        create_project_with_scan(
            project_id=project_id,
            scan_id=scan_id,
            name=Path(filename).stem,
            source_path=str(upload_path),
            file_count=file_summary["file_count"],
            total_lines=file_summary["total_lines"],
            detected_lang=lang_info.primary_language,
            detected_frameworks=lang_info.frameworks,
        )
        scores = run_local_scan(scan_id, file_nodes, lang_info)

        logger.info("Completed scan %s for upload %s", scan_id, filename)
        return UploadAcceptedResponse(
            status="accepted",
            scan_status="complete",
            project_id=project_id,
            scan_id=scan_id,
            filename=filename,
            saved_path=str(upload_path),
            extracted_path=str(extraction.extract_dir),
            file_count=file_summary["file_count"],
            total_lines=file_summary["total_lines"],
            detected_language=lang_info.primary_language,
            detected_frameworks=lang_info.frameworks,
            security_score=scores.security_score,
            total_issues=scores.total_issues,
            critical_count=scores.critical_count,
            max_upload_mb=settings.max_upload_mb,
            max_file_mb=settings.max_file_mb,
            max_extracted_mb=settings.max_extracted_mb,
            max_zip_file_count=settings.max_zip_file_count,
            extracted_size_bytes=extraction.extracted_size_bytes,
            zip_safety_checked=True,
            next_step="Scan complete. Open the report page or download the HTML report.",
        )
    finally:
        shutil.rmtree(extract_dir, ignore_errors=True)
