from __future__ import annotations

from pathlib import Path
import os
from uuid import uuid4

from apps.api.config import settings
from apps.api.db.repositories import (
    complete_local_scan_job,
    create_local_scan_job,
    create_project_with_scan,
    fail_local_scan_job,
)
from apps.api.services.scan_runner import run_local_scan
from packages.scanner_core.file_reader import read_project_files, summarize_file_tree
from packages.scanner_core.lang_detector import detect_language


FILE_ATTRIBUTE_HIDDEN = 0x2
FILE_ATTRIBUTE_SYSTEM = 0x4
BLOCKED_FOLDER_NAMES = {"windows", "program files", "program files (x86)", "programdata"}


class LocalFolderScanError(ValueError):
    pass


def is_same_or_inside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def configured_blocked_paths() -> list[Path]:
    candidates = [
        os.getenv("WINDIR"),
        os.getenv("SystemRoot"),
        os.getenv("ProgramFiles"),
        os.getenv("ProgramFiles(x86)"),
        os.getenv("ProgramData"),
        r"C:\Windows",
        r"C:\Program Files",
        r"C:\Program Files (x86)",
        r"C:\ProgramData",
    ]
    paths: list[Path] = []
    for candidate in candidates:
        if candidate:
            paths.append(Path(candidate))
    return paths


def has_hidden_or_system_marker(path: Path) -> bool:
    for part in path.parts:
        if part not in {path.anchor, "\\", "/"} and part.startswith("."):
            return True

    try:
        attributes = getattr(path.stat(), "st_file_attributes", 0)
    except OSError:
        return True
    return bool(attributes & (FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM))


def validate_local_folder(folder_path: str, *, allow_hidden_system: bool = False) -> Path:
    raw_path = folder_path.strip()
    if not raw_path:
        raise LocalFolderScanError("Folder path is required.")

    try:
        path = Path(raw_path).expanduser().resolve(strict=True)
    except OSError as exc:
        raise LocalFolderScanError("Folder does not exist or cannot be opened.") from exc

    if not path.is_dir():
        raise LocalFolderScanError("Path must point to a folder.")

    if path.parent == path:
        raise LocalFolderScanError("Scanning a drive or filesystem root is blocked.")

    home = Path.home().resolve()
    if path == home or path == home.parent:
        raise LocalFolderScanError("Scanning the user root folder is blocked. Choose a project subfolder.")

    if path.name.lower() in BLOCKED_FOLDER_NAMES:
        raise LocalFolderScanError("Scanning Windows or Program Files folders is blocked.")

    for blocked_path in configured_blocked_paths():
        try:
            if blocked_path.exists() and is_same_or_inside(path, blocked_path):
                raise LocalFolderScanError("Scanning system folders is blocked.")
        except OSError:
            continue

    if not allow_hidden_system and has_hidden_or_system_marker(path):
        raise LocalFolderScanError("Scanning hidden or system folders is blocked.")

    return path


def scan_local_folder(folder_path: str) -> dict[str, object]:
    project_dir = validate_local_folder(folder_path)
    max_file_bytes = settings.max_file_mb * 1024 * 1024
    file_nodes = read_project_files(
        project_dir,
        max_lines_per_file=settings.max_lines_per_file,
        max_file_bytes=max_file_bytes,
    )
    file_summary = summarize_file_tree(file_nodes)
    if file_summary["file_count"] == 0:
        raise LocalFolderScanError("Folder does not contain any readable source files.")

    lang_info = detect_language(file_nodes)
    project_id = str(uuid4())
    scan_id = str(uuid4())
    job_id = str(uuid4())

    create_project_with_scan(
        project_id=project_id,
        scan_id=scan_id,
        name=project_dir.name,
        source_path=str(project_dir),
        file_count=file_summary["file_count"],
        total_lines=file_summary["total_lines"],
        detected_lang=lang_info.primary_language,
        detected_frameworks=lang_info.frameworks,
    )
    create_local_scan_job(job_id, project_id, scan_id, str(project_dir))

    try:
        scores = run_local_scan(scan_id, file_nodes, lang_info)
        complete_local_scan_job(job_id, file_summary["file_count"], file_summary["total_lines"])
    except Exception as exc:
        fail_local_scan_job(job_id, str(exc))
        raise

    return {
        "status": "accepted",
        "scan_status": "complete",
        "job_id": job_id,
        "project_id": project_id,
        "scan_id": scan_id,
        "folder_path": str(project_dir),
        "project_name": project_dir.name,
        "file_count": file_summary["file_count"],
        "total_lines": file_summary["total_lines"],
        "detected_language": lang_info.primary_language,
        "detected_frameworks": lang_info.frameworks,
        "security_score": scores.security_score,
        "total_issues": scores.total_issues,
        "critical_count": scores.critical_count,
        "next_step": "Scan complete. Open the report or analysis dashboard.",
    }
