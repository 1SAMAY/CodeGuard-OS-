from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from packages.scanner_core.rule_loader import load_rules
from packages.scanner_core.scanners.common import issue_from_rule
from packages.shared.models import FileNode, Issue, LanguageInfo


PY_ROUTE_RE = re.compile(r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
JS_ROUTE_RE = re.compile(r"\b(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
RAW_SQL_RE = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", re.IGNORECASE)
INTERPOLATION_RE = re.compile(r"(f['\"]|\$\{|\.format\(|%s|\+\s*(?:req|request|body|params|user|id))")


@dataclass(frozen=True)
class RouteBlock:
    file: FileNode
    method: str
    path: str
    line_number: int
    lines: list[str]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def collect_route_blocks(files: list[FileNode]) -> list[RouteBlock]:
    routes: list[RouteBlock] = []
    for file in files:
        if file.extension not in {".py", ".js", ".ts", ".tsx"}:
            continue
        lines = file.content.splitlines()
        for index, line in enumerate(lines):
            route_match = PY_ROUTE_RE.search(line) if file.extension == ".py" else JS_ROUTE_RE.search(line)
            if route_match is None:
                continue
            method, route_path = route_match.groups()
            block = lines[index : min(len(lines), index + 40)]
            routes.append(
                RouteBlock(
                    file=file,
                    method=method.lower(),
                    path=route_path,
                    line_number=index + 1,
                    lines=block,
                )
            )
    return routes


def has_any(text: str, markers: tuple[str, ...]) -> bool:
    lower = text.lower()
    return any(marker.lower() in lower for marker in markers)


def find_raw_sql_line(route: RouteBlock) -> int | None:
    for offset, line in enumerate(route.lines):
        if RAW_SQL_RE.search(line) and INTERPOLATION_RE.search(line):
            return route.line_number + offset
    return None


def is_public_route(route: RouteBlock) -> bool:
    route_path = route.path.lower()
    return route.method == "get" and route_path in {"/", "/health", "/status", "/docs", "/openapi.json"}


def route_uses_file_upload(route: RouteBlock) -> bool:
    return has_any(route.text, ("UploadFile", "File(...", "req.file", "req.files", "multer", "multipart"))


def route_has_upload_guard(route: RouteBlock) -> bool:
    return has_any(
        route.text,
        ("content_type", "content-type", "mimetype", "allowed", "extension", "endswith", "suffix", "file_size"),
    )


def scan(files: list[FileNode], lang_info: LanguageInfo, rules_dir: Path) -> list[Issue]:
    rules = {rule.id: rule for rule in load_rules(rules_dir, "api.json")}
    issues: list[Issue] = []

    for route in collect_route_blocks(files):
        text = route.text
        raw_sql_line = find_raw_sql_line(route)
        if raw_sql_line is not None:
            issues.append(issue_from_rule(rules["API_001"], route.file, raw_sql_line))

        is_write_route = route.method in {"post", "put", "patch", "delete"}
        if is_write_route and not has_any(
            text,
            ("BaseModel", "Body(", "Query(", "Path(", "pydantic", "z.object", "zod", "joi", "express-validator"),
        ):
            issues.append(issue_from_rule(rules["API_002"], route.file, route.line_number))

        if not is_public_route(route) and not has_any(
            text,
            (
                "Depends(",
                "Security(",
                "get_current_user",
                "require_auth",
                "requireAuth",
                "verifyToken",
                "passport",
                "jwt",
                "auth",
                "permission",
            ),
        ):
            issues.append(issue_from_rule(rules["API_003"], route.file, route.line_number))

        if not has_any(text, ("try:", "except ", "try {", "catch (", ".catch(")):
            issues.append(issue_from_rule(rules["API_004"], route.file, route.line_number))

        if route_uses_file_upload(route) and not route_has_upload_guard(route):
            issues.append(issue_from_rule(rules["API_005"], route.file, route.line_number))

        if is_write_route and not has_any(text, ("rate_limit", "limiter", "slow_down", "throttle", "rateLimit")):
            issues.append(issue_from_rule(rules["API_006"], route.file, route.line_number))

    return issues
