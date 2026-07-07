from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath

from packages.shared.models import FileNode


BLOCK_COMMENT_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".css", ".scss", ".java", ".c", ".cpp", ".cs", ".go"}
LINE_COMMENT_PREFIXES = {
    ".py": ("#",),
    ".rb": ("#",),
    ".sh": ("#",),
    ".ps1": ("#",),
    ".js": ("//",),
    ".jsx": ("//",),
    ".ts": ("//",),
    ".tsx": ("//",),
    ".java": ("//",),
    ".c": ("//",),
    ".cpp": ("//",),
    ".cs": ("//",),
    ".go": ("//",),
    ".rs": ("//",),
    ".css": ("//",),
    ".scss": ("//",),
    ".sql": ("--",),
    ".html": ("<!--",),
    ".xml": ("<!--",),
}


def count_lines(file_node: FileNode) -> dict[str, int]:
    blank_lines = 0
    comment_lines = 0
    code_lines = 0
    in_block_comment = False
    line_prefixes = LINE_COMMENT_PREFIXES.get(file_node.extension, ())
    supports_block_comments = file_node.extension in BLOCK_COMMENT_EXTENSIONS

    for line in file_node.content.splitlines():
        stripped = line.strip()
        if not stripped:
            blank_lines += 1
            continue

        if in_block_comment:
            comment_lines += 1
            if "*/" in stripped:
                in_block_comment = False
            continue

        if supports_block_comments and stripped.startswith("/*"):
            comment_lines += 1
            if "*/" not in stripped:
                in_block_comment = True
            continue

        if any(stripped.startswith(prefix) for prefix in line_prefixes):
            comment_lines += 1
            continue

        code_lines += 1

    return {
        "total_lines": file_node.line_count,
        "blank_lines": blank_lines,
        "comment_lines": comment_lines,
        "code_lines": code_lines,
    }


def folder_paths(relative_path: str) -> list[str]:
    parent = PurePosixPath(relative_path).parent
    if str(parent) == ".":
        return ["/"]

    parts = parent.parts
    paths = ["/"]
    for index in range(1, len(parts) + 1):
        paths.append("/".join(parts[:index]))
    return paths


def analyze_metrics(files: list[FileNode]) -> dict[str, object]:
    file_metrics: list[dict[str, object]] = []
    folder_sizes: dict[str, dict[str, int]] = defaultdict(lambda: {"size_bytes": 0, "file_count": 0})

    for file_node in files:
        counts = count_lines(file_node)
        folder_path = str(PurePosixPath(file_node.relative_path).parent)
        if folder_path == ".":
            folder_path = "/"

        metric = {
            "file_path": file_node.relative_path,
            "folder_path": folder_path,
            "extension": file_node.extension,
            "size_bytes": file_node.size_bytes,
            **counts,
        }
        file_metrics.append(metric)

        for path in folder_paths(file_node.relative_path):
            folder_sizes[path]["size_bytes"] += file_node.size_bytes
            folder_sizes[path]["file_count"] += 1

    total_files = len(files)
    total_size = sum(file_node.size_bytes for file_node in files)
    largest = max(files, key=lambda item: item.size_bytes, default=None)
    smallest = min(files, key=lambda item: item.size_bytes, default=None)

    project_metrics = {
        "total_files": total_files,
        "total_lines": sum(int(metric["total_lines"]) for metric in file_metrics),
        "blank_lines": sum(int(metric["blank_lines"]) for metric in file_metrics),
        "comment_lines": sum(int(metric["comment_lines"]) for metric in file_metrics),
        "code_lines": sum(int(metric["code_lines"]) for metric in file_metrics),
        "average_file_size": round(total_size / total_files, 2) if total_files else 0,
        "largest_file": {
            "path": largest.relative_path if largest else "",
            "size_bytes": largest.size_bytes if largest else 0,
        },
        "smallest_file": {
            "path": smallest.relative_path if smallest else "",
            "size_bytes": smallest.size_bytes if smallest else 0,
        },
    }

    return {
        "project": project_metrics,
        "files": file_metrics,
        "folder_sizes": [
            {
                "folder_path": path,
                "size_bytes": values["size_bytes"],
                "file_count": values["file_count"],
            }
            for path, values in sorted(folder_sizes.items(), key=lambda item: item[0])
        ],
    }
