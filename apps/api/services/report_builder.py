from __future__ import annotations

import textwrap
from collections import Counter
from html import escape
from pathlib import Path


PDF_PAGE_WIDTH = 595
PDF_PAGE_HEIGHT = 842
PDF_MARGIN = 48
PDF_LINE_HEIGHT = 14
PDF_LINES_PER_PAGE = 52


def score_value(value: int | None) -> int:
    return 0 if value is None else value


def render_issue(issue: dict[str, object]) -> str:
    line = f":{issue['line_number']}" if issue.get("line_number") else ""
    return f"""
    <article class="issue {escape(str(issue['severity']))}">
      <div class="issue-top">
        <strong>{escape(str(issue['title']))}</strong>
        <span>{escape(str(issue['severity'])).upper()} &middot; {escape(str(issue['category']))}</span>
      </div>
      <p class="path">{escape(str(issue['file_path']))}{line}</p>
      <p>{escape(str(issue['message']))}</p>
      <p class="fix"><strong>Fix:</strong> {escape(str(issue['fix_suggestion']))}</p>
    </article>
    """


def build_html_report(scan: dict[str, object], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{scan['scan_id']}.html"
    issues = list(scan["issues"])
    category_counts = Counter(str(issue["category"]) for issue in issues)
    severity_counts = Counter(str(issue["severity"]) for issue in issues)
    issue_html = "\n".join(render_issue(issue) for issue in issues) or "<p>No issues found.</p>"
    frameworks = ", ".join(scan["detected_frameworks"]) if scan["detected_frameworks"] else "None detected"

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CodeGuard OS Report - {escape(str(scan['project_name']))}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 0; color: #1f2520; background: #f7f7f4; }}
    header {{ background: #173524; color: white; padding: 32px; }}
    main {{ padding: 28px; max-width: 1100px; margin: 0 auto; }}
    h1, h2 {{ margin: 0 0 12px; }}
    section {{ margin: 24px 0; }}
    .grid {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }}
    .card {{ background: white; border: 1px solid #d8ddd5; border-radius: 8px; padding: 16px; }}
    .score {{ font-size: 30px; font-weight: 700; }}
    .meta {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 18px; }}
    .issue {{ background: white; border: 1px solid #d8ddd5; border-left-width: 5px; border-radius: 8px; padding: 14px; margin: 12px 0; }}
    .issue-top {{ display: flex; justify-content: space-between; gap: 16px; }}
    .critical {{ border-left-color: #b42318; }}
    .high {{ border-left-color: #c2410c; }}
    .medium {{ border-left-color: #a16207; }}
    .low {{ border-left-color: #2563eb; }}
    .info {{ border-left-color: #475569; }}
    .path {{ font-family: Consolas, monospace; color: #59635a; }}
    .fix {{ background: #f1f5ef; padding: 10px; border-radius: 6px; }}
  </style>
</head>
<body>
  <header>
    <h1>CodeGuard OS Security Report</h1>
    <p>{escape(str(scan['project_name']))} &middot; {escape(str(scan['status']))}</p>
  </header>
  <main>
    <section class="grid">
      <div class="card"><div>Security</div><div class="score">{score_value(scan['security_score'])}</div></div>
      <div class="card"><div>Secrets</div><div class="score">{score_value(scan['secret_score'])}</div></div>
      <div class="card"><div>Backend</div><div class="score">{score_value(scan['backend_score'])}</div></div>
      <div class="card"><div>API</div><div class="score">{score_value(scan['api_score'])}</div></div>
      <div class="card"><div>Dependency</div><div class="score">{score_value(scan['dependency_score'])}</div></div>
    </section>

    <section class="card meta">
      <div><strong>Language:</strong> {escape(str(scan['detected_language']))}</div>
      <div><strong>Frameworks:</strong> {escape(frameworks)}</div>
      <div><strong>Files:</strong> {scan['file_count']}</div>
      <div><strong>Lines:</strong> {scan['total_lines']}</div>
      <div><strong>Total Issues:</strong> {scan['total_issues']}</div>
      <div><strong>Critical Issues:</strong> {scan['critical_count']}</div>
      <div><strong>Started:</strong> {escape(str(scan['started_at']))}</div>
      <div><strong>Completed:</strong> {escape(str(scan['completed_at']))}</div>
    </section>

    <section class="grid">
      <div class="card"><strong>Critical</strong><br>{severity_counts['critical']}</div>
      <div class="card"><strong>High</strong><br>{severity_counts['high']}</div>
      <div class="card"><strong>Medium</strong><br>{severity_counts['medium']}</div>
      <div class="card"><strong>Low</strong><br>{severity_counts['low']}</div>
      <div class="card"><strong>Dependency</strong><br>{category_counts['dependency']}</div>
    </section>

    <section>
      <h2>Issues</h2>
      {issue_html}
    </section>
  </main>
</body>
</html>
"""
    report_path.write_text(html, encoding="utf-8")
    return report_path


def clean_pdf_text(value: object) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    return text.encode("latin-1", errors="replace").decode("latin-1")


def pdf_escape(value: object) -> str:
    text = clean_pdf_text(value)
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def add_wrapped_line(lines: list[str], text: str, *, width: int = 92, indent: str = "") -> None:
    wrapped = textwrap.wrap(clean_pdf_text(text), width=width) or [""]
    for index, line in enumerate(wrapped):
        prefix = indent if index > 0 else ""
        lines.append(f"{prefix}{line}")


def build_pdf_lines(scan: dict[str, object]) -> list[str]:
    issues = list(scan["issues"])
    severity_counts = Counter(str(issue["severity"]) for issue in issues)
    category_counts = Counter(str(issue["category"]) for issue in issues)
    frameworks = ", ".join(scan["detected_frameworks"]) if scan["detected_frameworks"] else "None detected"

    lines = [
        "CodeGuard OS Security Report",
        f"Project: {scan['project_name']}",
        f"Status: {scan['status']}",
        f"Language: {scan['detected_language']}",
        f"Frameworks: {frameworks}",
        f"Files: {scan['file_count']}    Lines: {scan['total_lines']}",
        f"Started: {scan['started_at']}",
        f"Completed: {scan['completed_at']}",
        "",
        "Scores",
        f"Security: {score_value(scan['security_score'])}",
        f"Secrets: {score_value(scan['secret_score'])}",
        f"Backend: {score_value(scan['backend_score'])}",
        f"API: {score_value(scan['api_score'])}",
        f"Dependency: {score_value(scan['dependency_score'])}",
        "",
        "Issue Summary",
        f"Total: {scan['total_issues']}    Critical: {severity_counts['critical']}    High: {severity_counts['high']}    Medium: {severity_counts['medium']}    Low: {severity_counts['low']}",
        f"Secret: {category_counts['secret']}    Backend: {category_counts['backend']}    API: {category_counts['api']}    Dependency: {category_counts['dependency']}",
        "",
        "Top Issues",
    ]

    if not issues:
        lines.append("No issues found.")
        return lines

    for index, issue in enumerate(issues[:40], start=1):
        line_number = f":{issue['line_number']}" if issue.get("line_number") else ""
        add_wrapped_line(
            lines,
            f"{index}. {str(issue['severity']).upper()} [{issue['category']}] {issue['title']}",
        )
        add_wrapped_line(lines, f"   {issue['file_path']}{line_number}", width=88)
        add_wrapped_line(lines, f"   {issue['message']}", width=88, indent="   ")
        add_wrapped_line(lines, f"   Fix: {issue['fix_suggestion']}", width=88, indent="   ")
        lines.append("")

    if len(issues) > 40:
        lines.append(f"{len(issues) - 40} more issues are included in the HTML report.")

    return lines


def paginate_lines(lines: list[str]) -> list[list[str]]:
    return [lines[index : index + PDF_LINES_PER_PAGE] for index in range(0, len(lines), PDF_LINES_PER_PAGE)] or [[]]


def build_pdf_stream(lines: list[str]) -> bytes:
    commands = []
    y = PDF_PAGE_HEIGHT - PDF_MARGIN
    for index, line in enumerate(lines):
        font_size = 16 if index == 0 and line.startswith("CodeGuard OS") else 10
        commands.append(f"BT /F1 {font_size} Tf {PDF_MARGIN} {y} Td ({pdf_escape(line)}) Tj ET")
        y -= PDF_LINE_HEIGHT if font_size == 10 else 20
    return "\n".join(commands).encode("latin-1", errors="replace")


def write_simple_pdf(path: Path, lines: list[str]) -> None:
    pages = paginate_lines(lines)
    font_object_id = 3
    page_ids = [4 + page_index * 2 for page_index in range(len(pages))]
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(f'{page_id} 0 R' for page_id in page_ids)}] /Count {len(page_ids)} >>".encode(
            "ascii"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    for page_index, page_lines in enumerate(pages):
        page_id = page_ids[page_index]
        content_id = page_id + 1
        stream = build_pdf_stream(page_lines)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PDF_PAGE_WIDTH} {PDF_PAGE_HEIGHT}] "
                f"/Resources << /Font << /F1 {font_object_id} 0 R >> >> /Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        objects.append(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{object_id} 0 obj\n".encode("ascii"))
        pdf.extend(body)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(bytes(pdf))


def build_pdf_report(scan: dict[str, object], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{scan['scan_id']}.pdf"
    write_simple_pdf(report_path, build_pdf_lines(scan))
    return report_path
