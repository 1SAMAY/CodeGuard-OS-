from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from apps.api.config import settings
from apps.api.db.database import initialize_database
from apps.api.logging_config import configure_logging
from apps.api.routers import analysis, health, local_scan, projects, repository, reports, scans, upload

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    for directory in (
        settings.upload_dir,
        settings.report_dir,
        settings.log_dir,
        settings.cache_dir,
        settings.settings_dir,
        settings.sqlite_path.parent,
    ):
        directory.mkdir(parents=True, exist_ok=True)
    initialize_database()
    logger.info("Backend startup complete")
    try:
        yield
    finally:
        logger.info("Backend shutdown")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Local API for offline code security scanning.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(upload.router)
app.include_router(scans.router)
app.include_router(reports.router)
app.include_router(analysis.router)
app.include_router(projects.router)
app.include_router(local_scan.router)
app.include_router(repository.router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):
    logger.exception("Unhandled backend exception")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Unexpected server error.",
            "error_type": exc.__class__.__name__,
        },
    )
