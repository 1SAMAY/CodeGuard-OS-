from __future__ import annotations

from pathlib import Path

from packages.shared.models import FileNode


SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".next", "dist", "build", "venv", ".venv"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}
TEXT_SAMPLE_SIZE = 1024


def is_binary_file(path: Path) -> bool:
    try:
        with path.open("rb") as file:
            return b"\0" in file.read(TEXT_SAMPLE_SIZE)
    except OSError:
        return True


def should_skip_path(path: Path, project_dir: Path) -> bool:
    relative_parts = path.relative_to(project_dir).parts
    lower_parts = {part.lower() for part in relative_parts}
    if lower_parts.intersection(SKIP_DIRS):
        return True
    return path.name in SKIP_FILES


def read_project_files(
    project_dir: Path,
    *,
    max_lines_per_file: int = 10000,
    max_file_bytes: int | None = None,
) -> list[FileNode]:
    project_dir = project_dir.resolve()
    files: list[FileNode] = []
    for path in sorted(project_dir.rglob("*")):
        if not path.is_file():
            continue
        if should_skip_path(path, project_dir):
            continue
        size_bytes = path.stat().st_size
        if max_file_bytes is not None and size_bytes > max_file_bytes:
            continue
        if is_binary_file(path):
            continue

        relative_path = path.relative_to(project_dir).as_posix()
        content = path.read_text(encoding="utf-8", errors="replace")
        lines = content.splitlines()
        truncated = len(lines) > max_lines_per_file
        if truncated:
            content = "\n".join(lines[:max_lines_per_file])

        files.append(
            FileNode(
                filename=path.name,
                relative_path=relative_path,
                extension=path.suffix.lower(),
                size_bytes=size_bytes,
                content=content,
                line_count=min(len(lines), max_lines_per_file),
                truncated=truncated,
            )
        )
    return files


def summarize_file_tree(files: list[FileNode]) -> dict[str, int]:
    return {
        "file_count": len(files),
        "total_lines": sum(file.line_count for file in files),
        "total_bytes": sum(file.size_bytes for file in files),
        "truncated_files": sum(1 for file in files if file.truncated),
    }
