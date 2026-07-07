from __future__ import annotations

import ast
import re
from dataclasses import dataclass

from packages.shared.models import FileNode


PYTHON_EXTENSIONS = {".py"}
SCRIPT_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx"}
MAX_FINDINGS = 1000


@dataclass(frozen=True)
class Symbol:
    name: str
    line_number: int


def finding(
    *,
    file_path: str,
    line_number: int | None,
    finding_type: str,
    symbol: str,
    severity: str,
    message: str,
    suggestion: str,
) -> dict[str, object]:
    return {
        "file_path": file_path,
        "line_number": line_number,
        "finding_type": finding_type,
        "symbol": symbol,
        "severity": severity,
        "message": message,
        "suggestion": suggestion,
    }


def names_from_target(target: ast.AST) -> list[Symbol]:
    symbols: list[Symbol] = []
    if isinstance(target, ast.Name):
        symbols.append(Symbol(target.id, target.lineno))
    elif isinstance(target, (ast.Tuple, ast.List)):
        for child in target.elts:
            symbols.extend(names_from_target(child))
    elif isinstance(target, ast.Starred):
        symbols.extend(names_from_target(target.value))
    return symbols


def collect_python_symbols(tree: ast.AST) -> tuple[list[Symbol], list[Symbol], list[Symbol], list[Symbol], set[str]]:
    imports: list[Symbol] = []
    variables: list[Symbol] = []
    functions: list[Symbol] = []
    classes: list[Symbol] = []
    used_names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used_names.add(node.id)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split(".", 1)[0]
                imports.append(Symbol(name, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                name = alias.asname or alias.name
                imports.append(Symbol(name, node.lineno))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(Symbol(node.name, node.lineno))
        elif isinstance(node, ast.ClassDef):
            classes.append(Symbol(node.name, node.lineno))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                variables.extend(names_from_target(target))
        elif isinstance(node, ast.AnnAssign):
            variables.extend(names_from_target(node.target))
        elif isinstance(node, ast.AugAssign):
            variables.extend(names_from_target(node.target))
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            variables.extend(names_from_target(node.target))
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars is not None:
                    variables.extend(names_from_target(item.optional_vars))
        elif isinstance(node, ast.ExceptHandler) and node.name:
            variables.append(Symbol(node.name, node.lineno))

    return imports, variables, functions, classes, used_names


def check_unreachable_python_body(body: list[ast.stmt], file_path: str, results: list[dict[str, object]]) -> None:
    terminal: ast.stmt | None = None
    for statement in body:
        if terminal is not None:
            results.append(
                finding(
                    file_path=file_path,
                    line_number=getattr(statement, "lineno", None),
                    finding_type="unreachable_code",
                    symbol="",
                    severity="high",
                    message="Code after return, break, or continue will not run.",
                    suggestion="Remove the unreachable statement or move it before the control-flow exit.",
                )
            )
            continue

        if isinstance(statement, (ast.Return, ast.Break, ast.Continue, ast.Raise)):
            terminal = statement

    for statement in body:
        check_unreachable_python_node(statement, file_path, results)


def check_unreachable_python_node(node: ast.AST, file_path: str, results: list[dict[str, object]]) -> None:
    for field_name in ("body", "orelse", "finalbody"):
        child_body = getattr(node, field_name, None)
        if isinstance(child_body, list):
            check_unreachable_python_body(child_body, file_path, results)
    handlers = getattr(node, "handlers", None)
    if isinstance(handlers, list):
        for handler in handlers:
            check_unreachable_python_body(handler.body, file_path, results)


def detect_python_dead_code(file_node: FileNode) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    try:
        tree = ast.parse(file_node.content.lstrip("\ufeff"))
    except SyntaxError:
        return results

    imports, variables, _functions, _classes, used_names = collect_python_symbols(tree)
    functions = [
        Symbol(node.name, node.lineno)
        for node in getattr(tree, "body", [])
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    classes = [
        Symbol(node.name, node.lineno)
        for node in getattr(tree, "body", [])
        if isinstance(node, ast.ClassDef)
    ]

    for symbol in imports:
        if symbol.name not in used_names and not symbol.name.startswith("_"):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_import",
                    symbol=symbol.name,
                    severity="medium",
                    message=f"Import '{symbol.name}' is not used in this file.",
                    suggestion="Remove the import or use it where needed.",
                )
            )

    for symbol in variables:
        if symbol.name not in used_names and not symbol.name.startswith("_"):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_variable",
                    symbol=symbol.name,
                    severity="low",
                    message=f"Variable '{symbol.name}' is assigned but never read.",
                    suggestion="Remove the variable or use it in the code path.",
                )
            )

    for symbol in functions:
        if symbol.name not in used_names and not symbol.name.startswith("_"):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_function",
                    symbol=symbol.name,
                    severity="medium",
                    message=f"Function '{symbol.name}' is defined but not referenced.",
                    suggestion="Remove the function if it is no longer part of the project behavior.",
                )
            )

    for symbol in classes:
        if symbol.name not in used_names and not symbol.name.startswith("_"):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_class",
                    symbol=symbol.name,
                    severity="medium",
                    message=f"Class '{symbol.name}' is defined but not referenced.",
                    suggestion="Remove the class if it is no longer needed.",
                )
            )

    check_unreachable_python_body(getattr(tree, "body", []), file_node.relative_path, results)
    return results


def strip_script_comments(content: str) -> str:
    content = re.sub(r"/\*.*?\*/", "", content, flags=re.DOTALL)
    return re.sub(r"//.*", "", content)


def script_import_symbols(line: str) -> list[str]:
    stripped = line.strip()
    if not stripped.startswith("import ") or stripped.startswith("import \"") or stripped.startswith("import '"):
        return []

    named_match = re.search(r"\{(?P<named>[^}]+)\}", stripped)
    symbols: list[str] = []
    if named_match:
        for part in named_match.group("named").split(","):
            alias_match = re.search(r"\bas\s+([A-Za-z_$][\w$]*)", part)
            name = alias_match.group(1) if alias_match else part.strip().split(":", 1)[0].strip()
            if name:
                symbols.append(name)

    default_match = re.match(r"import\s+(?:type\s+)?([A-Za-z_$][\w$]*)", stripped)
    if default_match and "{" not in stripped and "*" not in stripped:
        symbols.append(default_match.group(1))

    namespace_match = re.search(r"\*\s+as\s+([A-Za-z_$][\w$]*)", stripped)
    if namespace_match:
        symbols.append(namespace_match.group(1))

    return symbols


def symbol_used_after_declaration(lines: list[str], symbol: Symbol) -> bool:
    pattern = re.compile(rf"\b{re.escape(symbol.name)}\b")
    for line_number, line in enumerate(lines, start=1):
        if line_number == symbol.line_number:
            continue
        if pattern.search(line):
            return True
    return False


def detect_script_unreachable(file_node: FileNode) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    terminal_depth: int | None = None
    depth = 0

    for line_number, line in enumerate(file_node.content.splitlines(), start=1):
        stripped = line.strip()
        opens = stripped.count("{")
        closes = stripped.count("}")

        if terminal_depth is not None:
            if stripped and stripped not in {"}", "};"} and depth >= terminal_depth:
                results.append(
                    finding(
                        file_path=file_node.relative_path,
                        line_number=line_number,
                        finding_type="unreachable_code",
                        symbol="",
                        severity="high",
                        message="Code after return, break, or continue will not run.",
                        suggestion="Remove the unreachable statement or move it before the control-flow exit.",
                    )
                )
            if depth + opens - closes < terminal_depth:
                terminal_depth = None

        if re.search(r"\b(return|break|continue)\b", stripped):
            terminal_depth = max(depth, 0)

        depth += opens - closes
        if depth < 0:
            depth = 0

    return results


def detect_script_dead_code(file_node: FileNode) -> list[dict[str, object]]:
    cleaned_lines = strip_script_comments(file_node.content).splitlines()
    imports: list[Symbol] = []
    variables: list[Symbol] = []
    functions: list[Symbol] = []
    classes: list[Symbol] = []

    for line_number, line in enumerate(cleaned_lines, start=1):
        for name in script_import_symbols(line):
            imports.append(Symbol(name, line_number))
        for match in re.finditer(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)", line):
            variables.append(Symbol(match.group(1), line_number))
        for match in re.finditer(r"\bfunction\s+([A-Za-z_$][\w$]*)", line):
            functions.append(Symbol(match.group(1), line_number))
        for match in re.finditer(r"\bclass\s+([A-Za-z_$][\w$]*)", line):
            classes.append(Symbol(match.group(1), line_number))

    results: list[dict[str, object]] = []
    for symbol in imports:
        if not symbol.name.startswith("_") and not symbol_used_after_declaration(cleaned_lines, symbol):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_import",
                    symbol=symbol.name,
                    severity="medium",
                    message=f"Import '{symbol.name}' is not used in this file.",
                    suggestion="Remove the import or use it where needed.",
                )
            )

    for symbol in variables:
        if not symbol.name.startswith("_") and not symbol_used_after_declaration(cleaned_lines, symbol):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_variable",
                    symbol=symbol.name,
                    severity="low",
                    message=f"Variable '{symbol.name}' is assigned but never read.",
                    suggestion="Remove the variable or use it in the code path.",
                )
            )

    for symbol in functions:
        if not symbol.name.startswith("_") and not symbol_used_after_declaration(cleaned_lines, symbol):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_function",
                    symbol=symbol.name,
                    severity="medium",
                    message=f"Function '{symbol.name}' is defined but not referenced.",
                    suggestion="Remove the function if it is no longer part of the project behavior.",
                )
            )

    for symbol in classes:
        if not symbol.name.startswith("_") and not symbol_used_after_declaration(cleaned_lines, symbol):
            results.append(
                finding(
                    file_path=file_node.relative_path,
                    line_number=symbol.line_number,
                    finding_type="unused_class",
                    symbol=symbol.name,
                    severity="medium",
                    message=f"Class '{symbol.name}' is defined but not referenced.",
                    suggestion="Remove the class if it is no longer needed.",
                )
            )

    results.extend(detect_script_unreachable(file_node))
    return results


def detect_dead_code(files: list[FileNode]) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for file_node in files:
        if file_node.extension in PYTHON_EXTENSIONS:
            findings.extend(detect_python_dead_code(file_node))
        elif file_node.extension in SCRIPT_EXTENSIONS:
            findings.extend(detect_script_dead_code(file_node))
        if len(findings) >= MAX_FINDINGS:
            return findings[:MAX_FINDINGS]
    return findings
