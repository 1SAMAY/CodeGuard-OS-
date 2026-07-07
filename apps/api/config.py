from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]


def _default_user_root() -> Path:
    configured = os.getenv("CODEGUARD_USER_DATA_DIR")
    if configured:
        return Path(configured)
    return Path.home() / "Documents" / "CodeGuard OS"


def _default_path(env_name: str, desktop_child: str, repo_child: str) -> Path:
    configured = os.getenv(env_name)
    if configured:
        return Path(configured)
    if os.getenv("CODEGUARD_DESKTOP") == "1":
        return _default_user_root() / desktop_child
    return ROOT_DIR / repo_child


class Settings:
    app_name: str = os.getenv("APP_NAME", "CodeGuard OS")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    root_dir: Path = ROOT_DIR
    user_data_dir: Path = _default_user_root()
    sqlite_path: Path = _default_path("SQLITE_PATH", "data/codeguard.db", "data/codeguard.db")
    upload_dir: Path = _default_path("UPLOAD_DIR", "uploads", "uploads")
    report_dir: Path = _default_path("REPORT_DIR", "reports", "reports")
    log_dir: Path = _default_path("LOG_DIR", "logs", "logs")
    cache_dir: Path = _default_path("CACHE_DIR", "cache", "cache")
    settings_dir: Path = _default_path("SETTINGS_DIR", "settings", "settings")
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
