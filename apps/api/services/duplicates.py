from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from dataclasses import dataclass

from packages.shared.models import FileNode


MIN_BLOCK_LINES = 6
WINDOW_STEP = 1
MAX_DUPLICATE_GROUPS = 200
MAX_SNIPPET_CHARS = 800
SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".go",
    ".rs",
    ".cs",
    ".php",
    ".rb",
}


@dataclass(frozen=True)
class NormalizedLine:
    line_number: int
    text: str


@dataclass(frozen=True)
class CodeBlock:
    file_path: str
    start_line: int
    end_line: int
    line_count: int
    block_hash: str
    snippet: str


def normalize_line(line: str, *, in_block_comment: bool) -> tuple[str, bool]:
    stripped = line.strip()
    if in_block_comment:
        if "*/" in stripped:
            stripped = stripped.split("*/", 1)[1]
            in_block_comment = False
        else:
            return "", True

    if "/*" in stripped:
        before, after = stripped.split("/*", 1)
        if "*/" in after:
            stripped = before + after.split("*/", 1)[1]
        else:
            stripped = before
            in_block_comment = True

    stripped = re.sub(r"#.*", "", stripped)
    stripped = re.sub(r"//.*", "", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    return stripped, in_block_comment


def normalized_lines(file_node: FileNode) -> list[NormalizedLine]:
    result: list[NormalizedLine] = []
    in_block_comment = False
    for line_number, line in enumerate(file_node.content.splitlines(), start=1):
        normalized, in_block_comment = normalize_line(line, in_block_comment=in_block_comment)
        if normalized:
            result.append(NormalizedLine(line_number=line_number, text=normalized))
    return result


def build_blocks(file_node: FileNode) -> list[CodeBlock]:
    if file_node.extension not in SUPPORTED_EXTENSIONS:
        return []

    lines = normalized_lines(file_node)
    if len(lines) < MIN_BLOCK_LINES:
        return []

    blocks: list[CodeBlock] = []
    for start in range(0, len(lines) - MIN_BLOCK_LINES + 1, WINDOW_STEP):
        window = lines[start : start + MIN_BLOCK_LINES]
        block_text = "\n".join(line.text for line in window)
        block_hash = hashlib.sha256(block_text.encode("utf-8")).hexdigest()
        blocks.append(
            CodeBlock(
                file_path=file_node.relative_path,
                start_line=window[0].line_number,
                end_line=window[-1].line_number,
                line_count=len(window),
                block_hash=block_hash,
                snippet=block_text[:MAX_SNIPPET_CHARS],
            )
        )
    return blocks


def detect_duplicates(files: list[FileNode]) -> list[dict[str, object]]:
    blocks_by_hash: dict[str, list[CodeBlock]] = defaultdict(list)
    for file_node in files:
        for block in build_blocks(file_node):
            blocks_by_hash[block.block_hash].append(block)

    duplicate_groups = [
        blocks
        for blocks in blocks_by_hash.values()
        if len({(block.file_path, block.start_line) for block in blocks}) > 1
    ]
    duplicate_groups.sort(key=lambda group: (-len(group), group[0].file_path, group[0].start_line))

    findings: list[dict[str, object]] = []
    for index, group in enumerate(duplicate_groups[:MAX_DUPLICATE_GROUPS], start=1):
        group_id = f"dup-{index:04d}"
        severity = "medium" if group[0].line_count < 10 else "high"
        for block in group:
            findings.append(
                {
                    "group_id": group_id,
                    "block_hash": block.block_hash,
                    "file_path": block.file_path,
                    "start_line": block.start_line,
                    "end_line": block.end_line,
                    "line_count": block.line_count,
                    "severity": severity,
                    "snippet": block.snippet,
                }
            )
    return findings
