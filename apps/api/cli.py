from __future__ import annotations

import argparse
from pathlib import Path

from apps.api.db.database import get_database_health, initialize_database
from apps.api.config import settings
from packages.scanner_core.engine import ScanEngine
from packages.scanner_core.file_reader import read_project_files, summarize_file_tree
from packages.scanner_core.lang_detector import detect_language


def init_db() -> None:
    initialize_database()
    health = get_database_health()
    tables = ", ".join(health["tables"]) if health["tables"] else "none"
    print(f"SQLite initialized: {health['path']}")
    print(f"Tables: {tables}")


def print_file_tree(project_dir: Path) -> None:
    files = read_project_files_for_cli(project_dir)
    summary = summarize_file_tree(files)
    print(f"Project: {project_dir}")
    print(
        "Files: {file_count} | Lines: {total_lines} | Bytes: {total_bytes} | Truncated: {truncated_files}".format(
            **summary
        )
    )
    for file in files:
        truncated = " truncated" if file.truncated else ""
        print(f"- {file.relative_path} ({file.size_bytes} bytes, {file.line_count} lines{truncated})")


def read_project_files_for_cli(project_dir: Path):
    return read_project_files(
        project_dir,
        max_lines_per_file=settings.max_lines_per_file,
        max_file_bytes=settings.max_file_mb * 1024 * 1024,
    )


def print_language(project_dir: Path) -> None:
    files = read_project_files_for_cli(project_dir)
    language = detect_language(files)
    print(f"Primary language: {language.primary_language}")
    print(f"Frameworks: {', '.join(language.frameworks) if language.frameworks else 'none'}")
    print(f"Docker: {language.has_docker}")
    print(f"Env files: {language.has_dotenv}")


def scan_project(project_dir: Path) -> None:
    files = read_project_files_for_cli(project_dir)
    language = detect_language(files)
    engine = ScanEngine(Path("packages/rules"))
    issues = engine.run(files, language)
    print(f"Primary language: {language.primary_language}")
    print(f"Frameworks: {', '.join(language.frameworks) if language.frameworks else 'none'}")
    print(f"Issues: {len(issues)}")
    for issue in issues:
        line = f":{issue.line_number}" if issue.line_number else ""
        print(f"- [{issue.severity}] {issue.rule_id} {issue.file_path}{line} - {issue.title}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CodeGuard OS local developer commands.")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("init-db", help="Initialize the local SQLite database.")
    file_tree_parser = subparsers.add_parser("file-tree", help="Print the readable file tree for a project.")
    file_tree_parser.add_argument("path", type=Path)
    language_parser = subparsers.add_parser("detect-language", help="Detect language and framework signals.")
    language_parser.add_argument("path", type=Path)
    scan_parser = subparsers.add_parser("scan", help="Run the local scanner engine on a project.")
    scan_parser.add_argument("path", type=Path)

    args = parser.parse_args()
    if args.command in {None, "init-db"}:
        init_db()
        return
    if args.command == "file-tree":
        print_file_tree(args.path)
        return
    if args.command == "detect-language":
        print_language(args.path)
        return
    if args.command == "scan":
        scan_project(args.path)
        return


if __name__ == "__main__":
    main()
