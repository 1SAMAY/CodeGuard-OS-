from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from apps.api.db.repositories import (
    get_analysis_summary,
    get_dead_code_findings,
    get_dependency_graph,
    get_duplicate_code_findings,
    get_project_metrics,
)


router = APIRouter(prefix="/api/analysis", tags=["analysis"])


def require_analysis(payload: dict[str, object] | None, project_id: str) -> dict[str, object]:
    if payload is None:
        raise HTTPException(status_code=404, detail=f"Analysis not found for project: {project_id}")
    return payload


@router.get("/{project_id}/metrics")
def read_project_metrics(project_id: str) -> dict[str, object]:
    return require_analysis(get_project_metrics(project_id), project_id)


@router.get("/{project_id}/dead-code")
def read_dead_code(
    project_id: str,
    severity: str | None = Query(default=None),
    file_type: str | None = Query(default=None),
) -> dict[str, object]:
    return require_analysis(
        get_dead_code_findings(project_id, severity=severity, file_type=file_type),
        project_id,
    )


@router.get("/{project_id}/duplicates")
def read_duplicates(
    project_id: str,
    severity: str | None = Query(default=None),
    file_type: str | None = Query(default=None),
) -> dict[str, object]:
    return require_analysis(
        get_duplicate_code_findings(project_id, severity=severity, file_type=file_type),
        project_id,
    )


@router.get("/{project_id}/dependency-graph")
def read_dependency_graph(project_id: str) -> dict[str, object]:
    return require_analysis(get_dependency_graph(project_id), project_id)


@router.get("/{project_id}/summary")
def read_analysis_summary(project_id: str) -> dict[str, object]:
    return require_analysis(get_analysis_summary(project_id), project_id)
