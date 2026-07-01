from __future__ import annotations

import json
from collections import Counter

from packages.shared.models import FileNode, LanguageInfo


EXTENSION_LANGUAGE = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
}


def package_dependencies(file: FileNode) -> dict[str, str]:
    try:
        data = json.loads(file.content)
    except json.JSONDecodeError:
        return {}
    return {
        **data.get("dependencies", {}),
        **data.get("devDependencies", {}),
    }


def detect_language(files: list[FileNode]) -> LanguageInfo:
    scores: Counter[str] = Counter()
    frameworks: set[str] = set()
    has_docker = False
    has_dotenv = False

    for file in files:
        if file.extension in EXTENSION_LANGUAGE:
            scores[EXTENSION_LANGUAGE[file.extension]] += max(file.line_count, 1)

        lower_name = file.filename.lower()
        if lower_name == "dockerfile":
            has_docker = True
            frameworks.add("Docker")
        if lower_name.startswith(".env"):
            has_dotenv = True

        if lower_name == "requirements.txt":
            content = file.content.lower()
            if "fastapi" in content:
                frameworks.add("FastAPI")
            if "django" in content:
                frameworks.add("Django")
            if "flask" in content:
                frameworks.add("Flask")
            scores["Python"] += 10

        if lower_name in {"pyproject.toml", "poetry.lock", "pipfile"}:
            scores["Python"] += 5

        if lower_name == "package.json":
            frameworks.add("Node.js")
            deps = package_dependencies(file)
            if "next" in deps:
                frameworks.add("Next.js")
            if "express" in deps:
                frameworks.add("Express")
            if "react" in deps:
                frameworks.add("React")
            if "vue" in deps:
                frameworks.add("Vue")
            if "@nestjs/core" in deps:
                frameworks.add("NestJS")
            if scores["TypeScript"] == 0 and scores["JavaScript"] == 0:
                scores["JavaScript"] += 5

    primary = scores.most_common(1)[0][0] if scores else "Unknown"
    return LanguageInfo(
        primary_language=primary,
        frameworks=sorted(frameworks),
        has_docker=has_docker,
        has_dotenv=has_dotenv,
    )
