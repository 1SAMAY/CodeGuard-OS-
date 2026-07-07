from __future__ import annotations

import math
from collections import defaultdict
from pathlib import PurePosixPath


SEVERITY_WEIGHTS = {
    "critical": 14,
    "high": 10,
    "medium": 5,
    "low": 2,
    "info": 1,
}

EXTENSION_LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript JSX",
    ".ts": "TypeScript",
    ".tsx": "TypeScript TSX",
    ".json": "JSON",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".md": "Markdown",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".sql": "SQL",
    ".sh": "Shell",
    ".ps1": "PowerShell",
    ".bat": "Batch",
}


def folder_path_for_file(file_path: str) -> str:
    parent = PurePosixPath(file_path).parent
    return "/" if str(parent) == "." else parent.as_posix()


def folder_paths_for_file(file_path: str) -> list[str]:
    folder = folder_path_for_file(file_path)
    if folder == "/":
        return ["/"]

    parts = PurePosixPath(folder).parts
    paths = ["/"]
    for index in range(1, len(parts) + 1):
        paths.append("/".join(parts[:index]))
    return paths


def parent_folder_path(folder_path: str) -> str | None:
    if folder_path == "/":
        return None
    parent = PurePosixPath(folder_path).parent
    return "/" if str(parent) == "." else parent.as_posix()


def folder_node_id(folder_path: str) -> str:
    return f"folder:{folder_path}"


def file_node_id(file_path: str) -> str:
    return f"file:{file_path}"


def language_for_extension(extension: str) -> str:
    if not extension:
        return "Unknown"
    return EXTENSION_LANGUAGES.get(extension.lower(), extension.lower().lstrip(".").upper() or "Unknown")


def blank_counts() -> dict[str, int]:
    return {
        "issue_count": 0,
        "security_issue_count": 0,
        "dead_code_count": 0,
        "duplicate_count": 0,
        "critical_count": 0,
        "high_count": 0,
        "medium_count": 0,
        "low_count": 0,
        "info_count": 0,
    }


def add_issue_count(counts: dict[str, int], source: str, severity: str) -> None:
    clean_severity = severity if severity in SEVERITY_WEIGHTS else "info"
    counts["issue_count"] += 1
    counts[f"{clean_severity}_count"] += 1
    if source == "security":
        counts["security_issue_count"] += 1
    elif source == "dead_code":
        counts["dead_code_count"] += 1
    elif source == "duplicate_code":
        counts["duplicate_count"] += 1


def add_issue_to_path(
    file_counts: dict[str, dict[str, int]],
    folder_counts: dict[str, dict[str, int]],
    *,
    file_path: str,
    source: str,
    severity: str,
) -> None:
    if not file_path:
        return

    add_issue_count(file_counts[file_path], source, severity)
    for folder_path in folder_paths_for_file(file_path):
        add_issue_count(folder_counts[folder_path], source, severity)


def collect_issue_counts(analysis_data: dict[str, object]) -> tuple[dict[str, dict[str, int]], dict[str, dict[str, int]]]:
    file_counts: dict[str, dict[str, int]] = defaultdict(blank_counts)
    folder_counts: dict[str, dict[str, int]] = defaultdict(blank_counts)
    scan = dict(analysis_data.get("scan", {}))
    dead_code = dict(analysis_data.get("dead_code", {}))
    duplicates = dict(analysis_data.get("duplicates", {}))

    for issue in list(scan.get("issues", [])):
        issue_dict = dict(issue)
        add_issue_to_path(
            file_counts,
            folder_counts,
            file_path=str(issue_dict.get("file_path", "")),
            source="security",
            severity=str(issue_dict.get("severity", "info")),
        )

    for finding in list(dead_code.get("findings", [])):
        finding_dict = dict(finding)
        add_issue_to_path(
            file_counts,
            folder_counts,
            file_path=str(finding_dict.get("file_path", "")),
            source="dead_code",
            severity=str(finding_dict.get("severity", "info")),
        )

    for finding in list(duplicates.get("findings", [])):
        finding_dict = dict(finding)
        add_issue_to_path(
            file_counts,
            folder_counts,
            file_path=str(finding_dict.get("file_path", "")),
            source="duplicate_code",
            severity=str(finding_dict.get("severity", "info")),
        )

    return file_counts, folder_counts


def calculate_risk_score(
    counts: dict[str, int],
    *,
    size_bytes: int,
    total_lines: int,
    dependency_count: int = 0,
    circular_count: int = 0,
) -> int:
    severity_score = sum(counts[f"{severity}_count"] * weight for severity, weight in SEVERITY_WEIGHTS.items())
    quality_score = counts["dead_code_count"] * 2 + counts["duplicate_count"] * 3
    size_score = min(18, size_bytes / 180_000 * 8 + total_lines / 800 * 8)
    dependency_score = min(16, dependency_count * 2 + circular_count * 10)
    return max(0, min(100, round(severity_score + quality_score + size_score + dependency_score)))


def is_truthy(value: object) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes"}
    return bool(value)


def folder_depth(folder_path: str) -> int:
    return 0 if folder_path == "/" else len(PurePosixPath(folder_path).parts)


def assign_folder_positions(folder_paths: list[str]) -> dict[str, dict[str, float]]:
    positions: dict[str, dict[str, float]] = {"/": {"x": 0.0, "y": 0.0, "z": 0.0}}
    by_depth: dict[int, list[str]] = defaultdict(list)
    for folder_path in folder_paths:
        if folder_path != "/":
            by_depth[folder_depth(folder_path)].append(folder_path)

    golden_angle = math.pi * (3 - math.sqrt(5))
    for depth in sorted(by_depth):
        folders = sorted(by_depth[depth])
        radius = 150 + depth * 125
        for index, folder_path in enumerate(folders):
            angle = index * golden_angle
            positions[folder_path] = {
                "x": math.cos(angle) * radius,
                "y": math.sin(angle) * radius,
                "z": depth * 42 + (index % 5) * 10,
            }
    return positions


def assign_file_position(
    folder_position: dict[str, float],
    *,
    index: int,
    total: int,
    size_bytes: int,
) -> dict[str, float]:
    angle = (math.tau * index) / max(total, 1)
    radius = 56 + min(130, total * 4) + min(55, math.sqrt(max(size_bytes, 0)) / 12)
    return {
        "x": folder_position["x"] + math.cos(angle) * radius,
        "y": folder_position["y"] + math.sin(angle) * radius,
        "z": folder_position["z"] + ((index % 7) - 3) * 18,
    }


def rounded_position(position: dict[str, float]) -> dict[str, int]:
    return {axis: round(value) for axis, value in position.items()}


def build_repository_graph(analysis_data: dict[str, object]) -> dict[str, object]:
    metrics = dict(analysis_data.get("metrics", {}))
    dependency_graph = dict(analysis_data.get("dependency_graph", {}))
    scan = dict(analysis_data.get("scan", {}))
    file_metrics = [dict(item) for item in list(metrics.get("files", []))]
    file_counts, folder_counts = collect_issue_counts(analysis_data)

    folder_metrics: dict[str, dict[str, int]] = defaultdict(lambda: {"size_bytes": 0, "total_lines": 0, "code_lines": 0, "file_count": 0})
    folder_metrics["/"]
    for file_metric in file_metrics:
        path = str(file_metric.get("file_path", ""))
        for folder_path in folder_paths_for_file(path):
            folder_entry = folder_metrics[folder_path]
            folder_entry["size_bytes"] += int(file_metric.get("size_bytes", 0))
            folder_entry["total_lines"] += int(file_metric.get("total_lines", 0))
            folder_entry["code_lines"] += int(file_metric.get("code_lines", 0))
            folder_entry["file_count"] += 1

    folder_positions = assign_folder_positions(sorted(folder_metrics))
    files_by_folder: dict[str, list[dict[str, object]]] = defaultdict(list)
    for file_metric in file_metrics:
        files_by_folder[folder_path_for_file(str(file_metric.get("file_path", "")))].append(file_metric)

    file_positions: dict[str, dict[str, int]] = {}
    for folder_path, files in files_by_folder.items():
        folder_position = folder_positions.get(folder_path, folder_positions["/"])
        for index, file_metric in enumerate(sorted(files, key=lambda item: str(item.get("file_path", "")))):
            file_path = str(file_metric.get("file_path", ""))
            position = assign_file_position(
                folder_position,
                index=index,
                total=len(files),
                size_bytes=int(file_metric.get("size_bytes", 0)),
            )
            file_positions[file_path] = rounded_position(position)

    dependency_nodes = {
        str(node.get("file_path", "")): dict(node)
        for node in list(dependency_graph.get("nodes", []))
        if dict(node).get("file_path")
    }
    dependency_edges = [dict(edge) for edge in list(dependency_graph.get("edges", []))]
    circular_paths = {
        str(path)
        for cycle in list(dependency_graph.get("cycles", []))
        for path in list(dict(cycle).get("files", []))
    }
    circular_counts_by_folder: dict[str, int] = defaultdict(int)
    for path in circular_paths:
        for folder_path in folder_paths_for_file(path):
            circular_counts_by_folder[folder_path] += 1

    nodes: list[dict[str, object]] = []
    for folder_path in sorted(folder_metrics, key=lambda path: (folder_depth(path), path)):
        metric = folder_metrics[folder_path]
        counts = folder_counts[folder_path]
        position = rounded_position(folder_positions.get(folder_path, folder_positions["/"]))
        nodes.append(
            {
                "id": folder_node_id(folder_path),
                "kind": "folder",
                "label": "root" if folder_path == "/" else PurePosixPath(folder_path).name,
                "path": folder_path,
                "folder_path": parent_folder_path(folder_path) or "/",
                "extension": "",
                "language": "Folder",
                "size_bytes": metric["size_bytes"],
                "total_lines": metric["total_lines"],
                "code_lines": metric["code_lines"],
                "file_count": metric["file_count"],
                "incoming_count": 0,
                "outgoing_count": 0,
                "dependency_count": 0,
                "orphan": False,
                "risk_score": calculate_risk_score(
                    counts,
                    size_bytes=metric["size_bytes"],
                    total_lines=metric["total_lines"],
                    circular_count=circular_counts_by_folder[folder_path],
                ),
                **counts,
                **position,
            }
        )

    for file_metric in sorted(file_metrics, key=lambda item: str(item.get("file_path", ""))):
        path = str(file_metric.get("file_path", ""))
        dependency_info = dependency_nodes.get(path, {})
        incoming_count = int(dependency_info.get("incoming_count", 0))
        outgoing_count = int(dependency_info.get("outgoing_count", 0))
        counts = file_counts[path]
        extension = str(file_metric.get("extension", ""))
        nodes.append(
            {
                "id": file_node_id(path),
                "kind": "file",
                "label": PurePosixPath(path).name,
                "path": path,
                "folder_path": folder_path_for_file(path),
                "extension": extension,
                "language": language_for_extension(extension),
                "size_bytes": int(file_metric.get("size_bytes", 0)),
                "total_lines": int(file_metric.get("total_lines", 0)),
                "code_lines": int(file_metric.get("code_lines", 0)),
                "file_count": 1,
                "incoming_count": incoming_count,
                "outgoing_count": outgoing_count,
                "dependency_count": incoming_count + outgoing_count,
                "orphan": is_truthy(dependency_info.get("orphan", False)),
                "risk_score": calculate_risk_score(
                    counts,
                    size_bytes=int(file_metric.get("size_bytes", 0)),
                    total_lines=int(file_metric.get("total_lines", 0)),
                    dependency_count=incoming_count + outgoing_count,
                    circular_count=1 if path in circular_paths else 0,
                ),
                **counts,
                **file_positions.get(path, {"x": 0, "y": 0, "z": 0}),
            }
        )

    node_ids = {str(node["id"]) for node in nodes}
    containment_edges: list[dict[str, object]] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def add_containment_edge(source: str, target: str) -> None:
        key = ("contains", source, target)
        if key in seen_edges or source not in node_ids or target not in node_ids:
            return
        seen_edges.add(key)
        containment_edges.append(
            {
                "id": f"contains:{source}->{target}",
                "source": source,
                "target": target,
                "kind": "contains",
                "label": "contains",
                "weight": 1,
                "is_circular": False,
            }
        )

    for folder_path in sorted(folder_metrics):
        parent = parent_folder_path(folder_path)
        if parent is not None:
            add_containment_edge(folder_node_id(parent), folder_node_id(folder_path))
    for file_metric in file_metrics:
        path = str(file_metric.get("file_path", ""))
        add_containment_edge(folder_node_id(folder_path_for_file(path)), file_node_id(path))

    graph_dependency_edges: list[dict[str, object]] = []
    external_import_count = 0
    for index, edge in enumerate(dependency_edges):
        source_path = str(edge.get("source_path", ""))
        target_path = edge.get("target_path")
        if not isinstance(target_path, str) or not target_path:
            external_import_count += 1
            continue
        source = file_node_id(source_path)
        target = file_node_id(target_path)
        if source not in node_ids or target not in node_ids:
            continue
        edge_id = str(edge.get("id") or f"{source_path}:{target_path}:{edge.get('line_number', index)}")
        graph_dependency_edges.append(
            {
                "id": f"dependency:{edge_id}",
                "source": source,
                "target": target,
                "kind": "dependency",
                "label": str(edge.get("import_name", "")),
                "source_path": source_path,
                "target_path": target_path,
                "import_name": str(edge.get("import_name", "")),
                "line_number": edge.get("line_number"),
                "dependency_type": str(edge.get("dependency_type", "local")),
                "is_circular": is_truthy(edge.get("is_circular", False)),
                "weight": 3 if is_truthy(edge.get("is_circular", False)) else 2,
            }
        )

    languages = sorted({str(node["language"]) for node in nodes if node["kind"] == "file"})
    folder_count = sum(1 for node in nodes if node["kind"] == "folder")
    file_count = sum(1 for node in nodes if node["kind"] == "file")
    dependency_edge_count = len(graph_dependency_edges)
    circular_edge_count = sum(1 for edge in graph_dependency_edges if edge.get("is_circular"))

    return {
        "project_id": analysis_data.get("project_id"),
        "scan_id": analysis_data.get("scan_id"),
        "project_name": scan.get("project_name") or analysis_data.get("project_id"),
        "nodes": nodes,
        "edges": [*containment_edges, *graph_dependency_edges],
        "languages": languages,
        "summary": {
            "total_nodes": len(nodes),
            "folder_count": folder_count,
            "file_count": file_count,
            "containment_edges": len(containment_edges),
            "dependency_edges": dependency_edge_count,
            "external_imports": external_import_count,
            "circular_edges": circular_edge_count,
            "orphan_files": len(list(dependency_graph.get("orphan_files", []))),
        },
    }
