from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DatabaseHealth(BaseModel):
    connected: bool
    path: str
    tables: list[str]
    missing_tables: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    app_name: str
    version: str
    database: DatabaseHealth


class UploadAcceptedResponse(BaseModel):
    status: Literal["accepted"]
    scan_status: Literal["complete", "failed"]
    project_id: str
    scan_id: str
    filename: str
    saved_path: str
    extracted_path: str
    file_count: int
    total_lines: int
    detected_language: str
    detected_frameworks: list[str]
    security_score: int
    total_issues: int
    critical_count: int
    max_upload_mb: int
    max_file_mb: int
    max_extracted_mb: int
    max_zip_file_count: int
    extracted_size_bytes: int
    zip_safety_checked: bool
    next_step: str


class UploadLimitsResponse(BaseModel):
    max_upload_mb: int
    max_file_mb: int
    max_extracted_mb: int
    max_zip_file_count: int
    max_zip_compression_ratio: int


class ScanStatusResponse(BaseModel):
    scan_id: str
    project_id: str
    project_name: str
    detected_language: str | None = None
    detected_frameworks: list[str] = Field(default_factory=list)
    status: Literal["pending", "running", "complete", "failed"]
    progress: int
    started_at: str
    completed_at: str | None = None
    error_message: str | None = None


class ScanListResponse(BaseModel):
    scans: list[dict[str, str]]


class IssueResponse(BaseModel):
    id: str
    file_path: str
    line_number: int | None = None
    severity: str
    category: str
    rule_id: str
    title: str
    message: str
    fix_suggestion: str
    confidence: str
    created_at: str


class ReportInfo(BaseModel):
    html_path: str | None = None
    pdf_path: str | None = None
    generated_at: str | None = None


class ScanDetailResponse(BaseModel):
    scan_id: str
    project_id: str
    project_name: str
    source_path: str
    status: str
    detected_language: str
    detected_frameworks: list[str]
    file_count: int
    total_lines: int
    security_score: int | None = None
    secret_score: int | None = None
    backend_score: int | None = None
    api_score: int | None = None
    dependency_score: int | None = None
    total_issues: int
    critical_count: int
    started_at: str
    completed_at: str | None = None
    error_message: str | None = None
    issues: list[IssueResponse]
    report: ReportInfo | None = None


class IssueListResponse(BaseModel):
    issues: list[IssueResponse]


class ReportResponse(BaseModel):
    scan_id: str
    html_path: str | None = None
    pdf_path: str | None = None
    generated_at: str | None = None
    download_url: str | None = None
    pdf_download_url: str | None = None


class DeleteScanResponse(BaseModel):
    deleted: bool
    scan_id: str


class LocalFolderScanRequest(BaseModel):
    folder_path: str = Field(min_length=1)


class LocalFolderScanResponse(BaseModel):
    status: Literal["accepted"]
    scan_status: Literal["complete", "failed"]
    job_id: str
    project_id: str
    scan_id: str
    folder_path: str
    project_name: str
    file_count: int
    total_lines: int
    detected_language: str
    detected_frameworks: list[str]
    security_score: int
    total_issues: int
    critical_count: int
    next_step: str
