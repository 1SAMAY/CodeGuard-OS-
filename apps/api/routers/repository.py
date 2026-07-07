from __future__ import annotations

from fastapi import APIRouter, HTTPException

from apps.api.db.repositories import get_project_analysis_data
from apps.api.services.repository_graph_builder import build_repository_graph


router = APIRouter(prefix="/api/repository", tags=["repository"])


@router.get("/{project_id}/graph")
def read_repository_graph(project_id: str) -> dict[str, object]:
    analysis_data = get_project_analysis_data(project_id)
    if analysis_data is None:
        raise HTTPException(status_code=404, detail=f"Repository graph data not found for project: {project_id}")
    return build_repository_graph(analysis_data)
