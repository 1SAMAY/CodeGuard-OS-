from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from apps.api.db.repositories import (
    get_project_analysis_data,
    get_project_health_score,
    save_project_health_score,
    save_risk_heatmap,
)
from apps.api.services.health_score import calculate_project_health_score
from apps.api.services.risk_heatmap import build_risk_heatmap


router = APIRouter(prefix="/api/projects", tags=["projects"])


def require_analysis_data(project_id: str) -> dict[str, object]:
    data = get_project_analysis_data(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Project analysis not found: {project_id}")
    return data


@router.get("/{project_id}/health-score")
def read_project_health_score(project_id: str) -> dict[str, object]:
    saved = get_project_health_score(project_id)
    if saved is not None:
        return saved

    data = require_analysis_data(project_id)
    health_score = calculate_project_health_score(data)
    save_project_health_score(str(data["project_id"]), str(data["scan_id"]), health_score)
    return get_project_health_score(project_id) or health_score


@router.get("/{project_id}/risk-heatmap")
def read_risk_heatmap(
    project_id: str,
    severity: str | None = Query(default=None),
) -> dict[str, object]:
    data = require_analysis_data(project_id)
    severity_filter = None if not severity or severity == "all" else severity
    heatmap = build_risk_heatmap(data, severity_filter=severity_filter)
    if severity_filter is None:
        save_risk_heatmap(str(data["project_id"]), str(data["scan_id"]), heatmap)
    return heatmap
