from __future__ import annotations

from fastapi import APIRouter

from apps.api.config import settings
from apps.api.db.database import get_database_health
from apps.api.schemas import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    database = get_database_health()
    is_ok = bool(database["connected"]) and not database["missing_tables"]
    return HealthResponse(
        status="ok" if is_ok else "degraded",
        app_name=settings.app_name,
        version=settings.app_version,
        database=database,
    )
