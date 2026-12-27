"""LitMatrix | turn Markdown paper notes into a comparison matrix.

Offline, Python 3.9+ standard library only. Reads Markdown notes with YAML-like
frontmatter or key: value metadata, audits completeness, and exports Markdown,
CSV, LaTeX, and HTML/JSON reports.
"""
import argparse
import csv
import datetime
import io
import json
import re
import sys
from html import escape
from pathlib import Path

SEV_ORDER = {"ERROR": 0, "WARN": 1, "INFO": 2}
REQUIRED = ("title", "year", "method", "datasets", "metrics")
LIST_FIELDS = {"datasets", "metrics"}
KNOWN_FIELDS = {
    "key", "title", "year", "venue", "method", "datasets", "metrics",
    "limitations", "url", "code", "notes",
}
KV_RE = re.compile(r"^\s*[-*]?\s*\*{0,2}([A-Za-z_]+)\*{0,2}\s*[:：]\s*(.*)$")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}


def issue(severity, code, file=None, key=None, message="", hint=""):
    return {"severity": severity, "code": code, "file": file, "key": key,
            "message": message, "hint": hint}


def split_list(value):
    text = str(value).strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    parts = re.split(r"[,，;；、]", text)
    return [re.sub(r"^[\s'\"]+|[\s'\"]+$", "", part) for part in parts if part.strip()]


def parse_note(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    meta = {}
    body_lines = []
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        end = None
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                end = index
                break
        if end is not None:
            for line in lines[1:end]:
                match = KV_RE.match(line)
                if match:
                    meta[match.group(1).lower()] = match.group(2).strip()
            body_lines = lines[end + 1:]
        else:
            body_lines = lines
    else:
        body_lines = lines
    for line in body_lines:
        match = KV_RE.match(line)
        if not match:
            continue
        name = match.group(1).lower()
        if name in KNOWN_FIELDS and name not in meta:
            meta[name] = match.group(2).strip()
    entry = {
        "file": path.name,
        "key": meta.get("key") or path.stem,
        "title": meta.get("title", "").strip(),
        "year": meta.get("year", "").strip(),
        "venue": meta.get("venue", "").strip(),
        "method": meta.get("method", "").strip(),
        "limitations": meta.get("limitations", "").strip(),
        "url": meta.get("url", "").strip(),
        "datasets": split_list(meta.get("datasets", "")),
        "metrics": split_list(meta.get("metrics", "")),
    }
    return entry


def collect_notes(notes_dir):
    root = Path(notes_dir)
    if not root.exists() or not root.is_dir():
        raise ValueError(f"notes directory not found: {root}")
    files = []
    for path in sorted(root.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        files.append(path)
    if not files:
        raise ValueError(f"no Markdown notes found in {root}")
    return [parse_note(path) for path in files]


def audit_entries(entries):
    issues = []
    seen_keys = {}
    seen_titles = {}
    current_year = datetime.date.today().year
    for entry in entries:
        key, title = entry["key"], entry["title"]
        file = entry["file"]
        if key in seen_keys:
            issues.append(issue("ERROR", "DUPLICATE_KEY", file, key,
                                f"duplicate note key '{key}' (also in {seen_keys[key]})",
                                "Give every note a unique key."))
        else:
            seen_keys[key] = file
        if not title:
            issues.append(issue("ERROR", "MISSING_TITLE", file, key,
                                "note has no title", "Add title: ... to the note metadata."))
        else:
            normalized = re.sub(r"[^a-z0-9]+", "", title.lower())
            if normalized in seen_titles and seen_titles[normalized] != key:
                issues.append(issue("WARN", "DUPLICATE_TITLE", file, key,
                                    f"title duplicates '{seen_titles[normalized]}': {title}",
                                    "Check whether two notes describe the same paper."))
            else:
                seen_titles[normalized] = key
        for field in REQUIRED:
            if field == "title":
                continue
            value = entry[field]
            if not value or (isinstance(value, list) and not value):
                issues.append(issue("WARN", "MISSING_FIELD", file, key,
                                    f"missing required field '{field}'",
                                    "Fill the field so the comparison matrix is complete."))
        year = entry["year"]
        if year:
            if not re.fullmatch(r"\d{4}", year) or not (1900 <= int(year) <= current_year + 1):
                issues.append(issue("WARN", "INVALID_YEAR", file, key,
                                    f"invalid publication year: '{year}'",
                                    "Use a four-digit year between 1900 and next year."))
        if not entry["limitations"]:
            issues.append(issue("WARN", "MISSING_LIMITATIONS", file, key,
                                "note has no limitations field",
                                "Record limitations to make the comparison useful."))
    issues.sort(key=lambda item: (SEV_ORDER[item["severity"]], item["file"], item["code"]))
    counts = {sev: sum(1 for item in issues if item["severity"] == sev) for sev in SEV_ORDER}
    return {
        "summary": {"notes": len(entries), "errors": counts["ERROR"],
                    "warnings": counts["WARN"], "infos": counts["INFO"]},
        "issues": issues,
        "entries": entries,
    }


def md_escape(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def latex_escape(value):
    mapping = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
               "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    lines = []
    for line in str(value).splitlines() or [""]:
        lines.append("".join(mapping.get(ch, ch) for ch in line))
    return r" \newline ".join(lines)


def matrix_rows(entries):
    rows = []
    for entry in sorted(entries, key=lambda e: (e["year"], e["key"])):
        rows.append([
            entry["key"], entry["year"], entry["venue"], entry["method"],
            "; ".join(entry["datasets"]), "; ".join(entry["metrics"]), entry["limitations"],
        ])
    return rows


def render_markdown(entries):
    lines = [
        "# Literature matrix",
        "",
        "| Key | Year | Venue | Method | Datasets | Metrics | Limitations |",
        "|---|---:|---|---|---|---|---|",
    ]
    for row in matrix_rows(entries):
        lines.append("| " + " | ".join(md_escape(cell) for cell in row) + " |")
    return "\n".join(lines) + "\n"


def render_csv(entries):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["key", "year", "venue", "method", "datasets", "metrics", "limitations"])
    writer.writerows(matrix_rows(entries))
    return buffer.getvalue()


def render_latex(entries):
    lines = [r"\begin{tabular}{lllllll}", r"\hline",
             r"Key & Year & Venue & Method & Datasets & Metrics & Limitations \\", r"\hline"]
    for row in matrix_rows(entries):
        lines.append(" & ".join(latex_escape(cell) for cell in row) + r" \\")
    lines += [r"\hline", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def render_html(report):
    def h(value):
        return escape(str(value), quote=True)
    s = report["summary"]
    head = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>LitMatrix · Audit</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:5vw 4vw;max-width:1220px;font:15px/1.55 system-ui,sans-serif;color:#1e2a2d;background:#faf8f2}
header{font:bold 13px/1.2 ui-monospace,Consolas,monospace;letter-spacing:2.4px;color:#0b6158}
h1{font:normal clamp(30px,5vw,48px) Georgia,serif;margin:18px 0 6px}p,small{color:#58686b}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:22px 0}
.card{background:#fff;border:1px solid #e2ded2;border-radius:10px;padding:14px 16px}
.card b{display:block;font:700 28px/1.1 Georgia,serif;margin-bottom:4px}
.card span{font:600 11px/1.3 ui-monospace,Consolas,monospace;letter-spacing:1.2px;color:#6a787a}
.card.ERROR b{color:#b23a2a}.card.WARN b{color:#9a6a00}
section{margin:30px 0}h2{font:normal 24px/1.2 Georgia,serif;margin:0 0 12px}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e2ded2;font-size:14px}
th,td{padding:10px;border-bottom:1px solid #ece8dc;text-align:left;vertical-align:top}
th{background:#f1eee4;font:600 11px/1.3 ui-monospace,Consolas,monospace;letter-spacing:1px;text-transform:uppercase;color:#526265}
.badge{display:inline-block;padding:2px 7px;border-radius:999px;font:700 11px/1.4 ui-monospace,Consolas,monospace}
.badge.ERROR{background:#f7dfd9;color:#9c2f20}.badge.WARN{background:#f6ecd0;color:#7c5600}
code{font-family:ui-monospace,Consolas,monospace}.table-wrap{overflow-x:auto}
.note{background:#fff;border-left:3px solid #0b6158;padding:12px 16px;margin:18px 0;color:#4c5c5f}
@media(max-width:760px){th,td{padding:8px;font-size:13px}}</style>
<header>◩ &nbsp; LIT MATRIX &nbsp; / &nbsp; AUDIT</header><h1>Compare the papers at a glance</h1>
<p>Parsed <b>""" + str(s["notes"]) + """</b> note(s). Matrix exports and issues are based only on the supplied notes."""
    cards = '<div class="cards">'
    cards += f'<div class="card"><b>{s["notes"]}</b><span>NOTES</span></div>'
    cards += f'<div class="card ERROR"><b>{s["errors"]}</b><span>ERROR</span></div>'
    cards += f'<div class="card WARN"><b>{s["warnings"]}</b><span>WARN</span></div>'
    cards += "</div>"
    matrix_rows_html = []
    for row in matrix_rows(report["entries"]):
        matrix_rows_html.append("<tr>" + "".join(f"<td>{h(cell)}</td>" for cell in row) + "</tr>")
    matrix_html = ('<section><h2>Comparison matrix</h2><div class="table-wrap"><table><thead><tr>'
                   '<th>Key</th><th>Year</th><th>Venue</th><th>Method</th><th>Datasets</th>'
                   '<th>Metrics</th><th>Limitations</th></tr></thead><tbody>'
                   + "".join(matrix_rows_html) + "</tbody></table></div></section>")
    issue_rows = []
    for item in report["issues"]:
        issue_rows.append(
            f'<tr><td><span class="badge {h(item["severity"])}">{h(item["severity"])}</span></td>'
            f'<td><code>{h(item["code"])}</code></td><td>{h(item.get("file") or "—")}</td>'
            f'<td>{h(item.get("key") or "—")}</td><td>{h(item["message"])}</td>'
            f'<td>{h(item["hint"])}</td></tr>'
        )
    issues_html = ('<section><h2>Issues</h2><div class="table-wrap"><table><thead><tr>'
                   '<th>Severity</th><th>Code</th><th>File</th><th>Key</th><th>Finding</th>'
                   '<th>Hint</th></tr></thead><tbody>'
                   + ("".join(issue_rows) or '<tr><td colspan="6">No issues found.</td></tr>')
                   + "</tbody></table></div></section>")
    tail = """<div class="note">Only the supplied notes were checked. Missing fields are reported,
not filled in; verify every entry against the actual paper before sharing the matrix.
<br><br>仅检查提供的笔记；缺失字段只报告、不自动补造；分享矩阵前请对照论文原文核对。</div></html>"""
    return head + cards + matrix_html + issues_html + tail


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="list notes and missing fields")
    scan.add_argument("notes_dir", type=Path)
    audit_p = sub.add_parser("audit", help="audit notes and write matrix/report files")
    audit_p.add_argument("notes_dir", type=Path)
    audit_p.add_argument("--out", type=Path, default=Path("out"))
    matrix_p = sub.add_parser("matrix", help="print the matrix")
    matrix_p.add_argument("notes_dir", type=Path)
    matrix_p.add_argument("--format", choices=["markdown", "csv", "latex"], default="markdown")
    args = parser.parse_args(argv)
    try:
        entries = collect_notes(args.notes_dir)
        report = audit_entries(entries)
        if args.command == "scan":
            print(f"Notes: {len(entries)}")
            for item in report["issues"]:
                loc = item.get("key") or item.get("file") or "-"
                print(f"  {item['severity']:<5} {item['code']} {loc} — {item['message']}")
            return 0
        if args.command == "matrix":
            renderer = {"markdown": render_markdown, "csv": render_csv, "latex": render_latex}[args.format]
            print(renderer(entries), end="")
            return 0
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "matrix.md").write_text(render_markdown(entries), encoding="utf-8")
        (args.out / "matrix.csv").write_text(render_csv(entries), encoding="utf-8")
        (args.out / "matrix.tex").write_text(render_latex(entries), encoding="utf-8")
        (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        (args.out / "report.html").write_text(render_html(report), encoding="utf-8")
        s = report["summary"]
        print(f"NOTES {s['notes']}  ERROR {s['errors']}  WARN {s['warnings']}")
        for item in report["issues"]:
            print(f"  {item['severity']:<5} {item['code']} {item.get('key') or item.get('file')} — {item['message']}")
        if s["errors"]:
            return 2
        if s["warnings"]:
            return 1
        return 0
    except (OSError, ValueError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
