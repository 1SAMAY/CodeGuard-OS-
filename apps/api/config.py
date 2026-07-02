from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
USER_DATA_DIR = os.getenv("CODEGUARD_USER_DATA_DIR")
DESKTOP_DATA_ROOT = Path(USER_DATA_DIR) if USER_DATA_DIR else None
DATA_ROOT = DESKTOP_DATA_ROOT if DESKTOP_DATA_ROOT else ROOT_DIR


def default_path(desktop_child: str, local_child: str) -> Path:
    if DESKTOP_DATA_ROOT:
        return DESKTOP_DATA_ROOT / desktop_child
    return ROOT_DIR / local_child


class Settings:
    app_name: str = os.getenv("APP_NAME", "CodeGuard OS")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    root_dir: Path = ROOT_DIR
    data_root: Path = DATA_ROOT
    sqlite_path: Path = Path(os.getenv("SQLITE_PATH", default_path("database/codeguard.db", "data/codeguard.db")))
    upload_dir: Path = Path(os.getenv("UPLOAD_DIR", default_path("uploads", "uploads")))
    report_dir: Path = Path(os.getenv("REPORT_DIR", default_path("reports", "reports")))
    log_dir: Path = Path(os.getenv("LOG_DIR", default_path("logs", "logs")))
    cache_dir: Path = Path(os.getenv("CACHE_DIR", default_path("cache", "cache")))
    settings_dir: Path = Path(os.getenv("SETTINGS_DIR", default_path("settings", "settings")))
    allowed_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "app://codeguard-os,null,http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ]
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "250"))
    max_file_mb: int = int(os.getenv("MAX_FILE_MB", "5"))
    max_extracted_mb: int = int(os.getenv("MAX_EXTRACTED_MB", "750"))
    max_zip_file_count: int = int(os.getenv("MAX_ZIP_FILE_COUNT", "10000"))
    max_zip_compression_ratio: int = int(os.getenv("MAX_ZIP_COMPRESSION_RATIO", "100"))
    max_lines_per_file: int = int(os.getenv("MAX_LINES_PER_FILE", "10000"))


settings = Settings()
