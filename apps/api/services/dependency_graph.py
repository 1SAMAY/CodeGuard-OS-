from __future__ import annotations

import ast
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import PurePosixPath

from packages.shared.models import FileNode


PYTHON_EXTENSIONS = {".py"}
SCRIPT_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx"}
GRAPH_EXTENSIONS = PYTHON_EXTENSIONS | SCRIPT_EXTENSIONS
SCRIPT_EXT_CANDIDATES = ("", ".ts", ".tsx", ".js", ".jsx", ".json", "/index.ts", "/index.tsx", "/index.js", "/index.jsx")


@dataclass(frozen=True)
class ImportRef:
    source_path: str
    import_name: str
    line_number: int


def module_name_for_path(relative_path: str) -> str:
    path = PurePosixPath(relative_path)
    without_suffix = path.with_suffix("")
    if without_suffix.name == "__init__":
        without_suffix = without_suffix.parent
    return ".".join(part for part in without_suffix.parts if part)


def build_module_maps(files: list[FileNode]) -> tuple[dict[str, str], dict[str, str]]:
    module_to_path: dict[str, str] = {}
    basename_candidates: dict[str, list[str]] = defaultdict(list)
    for file_node in files:
        if file_node.extension not in GRAPH_EXTENSIONS:
            continue
        module_name = module_name_for_path(file_node.relative_path)
        if module_name:
            module_to_path[module_name] = file_node.relative_path
        basename_candidates[PurePosixPath(file_node.relative_path).stem].append(file_node.relative_path)

    basename_to_path = {
        basename: paths[0]
        for basename, paths in basename_candidates.items()
        if len(paths) == 1 and basename != "__init__"
    }
    return module_to_path, basename_to_path


def resolve_python_module(import_name: str, module_to_path: dict[str, str], basename_to_path: dict[str, str]) -> str | None:
    candidates = import_name.split(".")
    for index in range(len(candidates), 0, -1):
        candidate = ".".join(candidates[:index])
        if candidate in module_to_path:
            return module_to_path[candidate]
    root_name = candidates[0] if candidates else import_name
    return basename_to_path.get(root_name)


def source_package(source_path: str) -> list[str]:
    module = module_name_for_path(source_path)
    parts = module.split(".") if module else []
    if PurePosixPath(source_path).name == "__init__.py":
        return parts
    return parts[:-1]


def resolve_relative_python_import(source_path: str, level: int, module: str | None, imported_name: str | None = None) -> str:
    package_parts = source_package(source_path)
    keep = max(len(package_parts) - level + 1, 0)
    base = package_parts[:keep]
    if module:
        base.extend(part for part in module.split(".") if part)
    if imported_name:
        base.append(imported_name)
    return ".".join(base)


def parse_python_imports(file_node: FileNode) -> list[ImportRef]:
    imports: list[ImportRef] = []
    try:
        tree = ast.parse(file_node.content.lstrip("\ufeff"))
    except SyntaxError:
        return imports

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(
                    ImportRef(
                        source_path=file_node.relative_path,
                        import_name=alias.name,
                        line_number=node.lineno,
                    )
                )
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                if node.module:
                    imports.append(
                        ImportRef(
                            source_path=file_node.relative_path,
                            import_name=resolve_relative_python_import(file_node.relative_path, node.level, node.module),
                            line_number=node.lineno,
                        )
                    )
                else:
                    for alias in node.names:
                        if alias.name != "*":
                            imports.append(
                                ImportRef(
                                    source_path=file_node.relative_path,
                                    import_name=resolve_relative_python_import(
                                        file_node.relative_path,
                                        node.level,
                                        None,
                                        alias.name,
                                    ),
                                    line_number=node.lineno,
                                )
                            )
            elif node.module:
                imported_names = [alias.name for alias in node.names if alias.name != "*"]
                if imported_names:
                    for imported_name in imported_names:
                        imports.append(
                            ImportRef(
                                source_path=file_node.relative_path,
                                import_name=f"{node.module}.{imported_name}",
                                line_number=node.lineno,
                            )
                        )
                imports.append(
                    ImportRef(
                        source_path=file_node.relative_path,
                        import_name=node.module,
                        line_number=node.lineno,
                    )
                )
    return imports


def script_import_names(content: str) -> list[tuple[str, int]]:
    imports: list[tuple[str, int]] = []
    patterns = [
        re.compile(r"\bimport\s+(?:[^\"']+\s+from\s+)?[\"']([^\"']+)[\"']"),
        re.compile(r"\bexport\s+[^\"']+\s+from\s+[\"']([^\"']+)[\"']"),
        re.compile(r"\brequire\(\s*[\"']([^\"']+)[\"']\s*\)"),
    ]
    for line_number, line in enumerate(content.splitlines(), start=1):
        for pattern in patterns:
            for match in pattern.finditer(line):
                imports.append((match.group(1), line_number))
    return imports


def resolve_script_import(source_path: str, import_name: str, file_paths: set[str]) -> str | None:
    if not import_name.startswith("."):
        return None

    source_dir = PurePosixPath(source_path).parent
    base = (source_dir / import_name).as_posix()
    parts: list[str] = []
    for part in PurePosixPath(base).parts:
        if part == ".":
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    normalized_base = PurePosixPath(*parts).as_posix() if parts else ""

    for suffix in SCRIPT_EXT_CANDIDATES:
        candidate = f"{normalized_base}{suffix}"
        if candidate in file_paths:
            return candidate
    return None


def parse_script_imports(file_node: FileNode) -> list[ImportRef]:
    return [
        ImportRef(source_path=file_node.relative_path, import_name=import_name, line_number=line_number)
        for import_name, line_number in script_import_names(file_node.content)
    ]


def strong_components(nodes: set[str], adjacency: dict[str, set[str]]) -> list[list[str]]:
    index = 0
    stack: list[str] = []
    indexes: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    on_stack: set[str] = set()
    components: list[list[str]] = []

    def visit(node: str) -> None:
        nonlocal index
        indexes[node] = index
        lowlinks[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)

        for target in adjacency.get(node, set()):
            if target not in indexes:
                visit(target)
                lowlinks[node] = min(lowlinks[node], lowlinks[target])
            elif target in on_stack:
                lowlinks[node] = min(lowlinks[node], indexes[target])

        if lowlinks[node] == indexes[node]:
            component: list[str] = []
            while stack:
                item = stack.pop()
                on_stack.remove(item)
                component.append(item)
                if item == node:
                    break
            components.append(sorted(component))

    for node in sorted(nodes):
        if node not in indexes:
            visit(node)
    return components


def build_dependency_graph(files: list[FileNode]) -> dict[str, object]:
    graph_files = [file_node for file_node in files if file_node.extension in GRAPH_EXTENSIONS]
    file_paths = {file_node.relative_path for file_node in graph_files}
    module_to_path, basename_to_path = build_module_maps(graph_files)

    edges: list[dict[str, object]] = []
    for file_node in graph_files:
        refs = parse_python_imports(file_node) if file_node.extension in PYTHON_EXTENSIONS else parse_script_imports(file_node)
        for ref in refs:
            if file_node.extension in PYTHON_EXTENSIONS:
                target_path = resolve_python_module(ref.import_name, module_to_path, basename_to_path)
            else:
                target_path = resolve_script_import(ref.source_path, ref.import_name, file_paths)
            if target_path == ref.source_path:
                target_path = None
            edges.append(
                {
                    "source_path": ref.source_path,
                    "target_path": target_path,
                    "import_name": ref.import_name,
                    "line_number": ref.line_number,
                    "dependency_type": "local" if target_path else "external",
                    "is_circular": False,
                }
            )

    local_adjacency: dict[str, set[str]] = defaultdict(set)
    incoming: dict[str, int] = defaultdict(int)
    outgoing: dict[str, int] = defaultdict(int)
    for edge in edges:
        target_path = edge["target_path"]
        source_path = str(edge["source_path"])
        if isinstance(target_path, str) and target_path:
            local_adjacency[source_path].add(target_path)
            outgoing[source_path] += 1
            incoming[target_path] += 1

    components = strong_components(file_paths, local_adjacency)
    cyclic_components = [
        component
        for component in components
        if len(component) > 1 or any(node in local_adjacency.get(node, set()) for node in component)
    ]
    cyclic_sets = [set(component) for component in cyclic_components]

    for edge in edges:
        source_path = str(edge["source_path"])
        target_path = edge["target_path"]
        if isinstance(target_path, str) and any(source_path in group and target_path in group for group in cyclic_sets):
            edge["is_circular"] = True

    orphan_files = sorted(
        path
        for path in file_paths
        if incoming.get(path, 0) == 0 and outgoing.get(path, 0) == 0
    )
    nodes = [
        {
            "file_path": path,
            "incoming_count": incoming.get(path, 0),
            "outgoing_count": outgoing.get(path, 0),
            "orphan": path in set(orphan_files),
        }
        for path in sorted(file_paths)
    ]

    return {
        "nodes": nodes,
        "edges": edges,
        "cycles": [{"files": component} for component in cyclic_components],
        "orphan_files": orphan_files,
    }
