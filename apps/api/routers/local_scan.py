from __future__ import annotations

from fastapi import APIRouter, HTTPException

from apps.api.schemas import LocalFolderScanRequest, LocalFolderScanResponse
from apps.api.services.local_folder_scanner import LocalFolderScanError, scan_local_folder


router = APIRouter(prefix="/api/projects", tags=["local scan"])


@router.post("/scan-folder", response_model=LocalFolderScanResponse)
def scan_folder(request: LocalFolderScanRequest) -> LocalFolderScanResponse:
    try:
        result = scan_local_folder(request.folder_path)
    except LocalFolderScanError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return LocalFolderScanResponse(**result)
