#!/usr/bin/env python3
"""Summarise measurable NovelForge project health without modifying files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from check_project import check_project, tables

OPEN_OBLIGATIONS = {"OPEN", "BLOCKED"}
OPEN_QUESTIONS = {"OPEN", "DEFERRED"}


def field(text: str, label: str) -> str | None:
    match = re.search(rf"^\s*-?\s*{re.escape(label)}:\s*(.*?)\s*$", text, re.IGNORECASE | re.MULTILINE)
    if not match:
        return None
    value = match.group(1).strip().strip("`")
    if not value or " / " in value or value.upper() in {"UNRESOLVED", "TBC", "TODO"}:
        return None
    return value


def indexed_rows(path: Path, required: tuple[str, ...]) -> list[dict]:
    for header, rows in tables(path):
        if not set(required).issubset(header):
            continue
        out = []
        for line, row in rows:
            record = {key: (row[header.index(key)].strip() if header.index(key) < len(row) else "") for key in required}
            out.append({"line": line, **record})
        return out
    return []


def report(project: Path) -> dict:
    project = project.resolve()
    bible_path = project / "NOVEL_BIBLE.md"
    if not bible_path.is_file():
        raise ValueError("project root has no NOVEL_BIBLE.md")
    bible = bible_path.read_text(encoding="utf-8", errors="replace")

    obligation_path = project / "obligations" / "INDEX.md"
    obligations = indexed_rows(obligation_path, ("ID", "Expected window", "Status")) if obligation_path.is_file() else []
    open_obligations = [
        {"id": row["ID"], "window": row["Expected window"], "status": row["Status"], "file": f"obligations/INDEX.md:{row['line']}"}
        for row in obligations if row["Status"].upper() in OPEN_OBLIGATIONS
    ]

    finding_path = project / "quality" / "FINDINGS.md"
    findings = indexed_rows(finding_path, ("ID", "Severity", "Finding")) if finding_path.is_file() else []
    accepted_ids: set[str] = set()
    if finding_path.is_file():
        finding_text = finding_path.read_text(encoding="utf-8", errors="replace")
        accepted_section = re.search(
            r"^## Accepted risks\s*$([\s\S]*?)(?=^## |\Z)", finding_text, re.MULTILINE
        )
        if accepted_section:
            accepted_ids = {
                match.upper() for match in re.findall(
                    r"^\|\s*(F-\d+)\s*\|", accepted_section.group(1), re.MULTILINE
                )
            }
    open_findings = [
        {"id": row["ID"], "severity": row["Severity"], "finding": row["Finding"], "file": f"quality/FINDINGS.md:{row['line']}"}
        for row in findings
        if row["ID"].startswith("F-") and row["Finding"] and row["ID"].upper() not in accepted_ids
    ]

    unresolved_path = project / "canon" / "unresolved.md"
    questions = indexed_rows(unresolved_path, ("ID", "Question", "Status")) if unresolved_path.is_file() else []
    unresolved = [
        {"id": row["ID"], "question": row["Question"], "status": row["Status"], "file": f"canon/unresolved.md:{row['line']}"}
        for row in questions if row["Status"].upper() in OPEN_QUESTIONS
    ]

    chapter_counts: Counter[str] = Counter()
    chapter_records = 0
    declared_chapter_state = None
    for header, rows in tables(bible_path):
        if not {"Domain", "State"}.issubset(header):
            continue
        domain_col, state_col = header.index("Domain"), header.index("State")
        declared_chapter_state = next(
            (row[state_col] for _, row in rows
             if domain_col < len(row) and row[domain_col].strip().lower() == "chapters and scenes"
             and state_col < len(row)),
            None,
        )
        break
    chapters_dir = project / "chapters"
    if chapters_dir.is_dir():
        for path in chapters_dir.rglob("*.md"):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            status = field(text, "Status")
            if status and re.search(r"^\s*Chapter:\s*\S", text, re.MULTILINE | re.IGNORECASE):
                chapter_records += 1
                chapter_counts[status.upper()] += 1

    integrity = check_project(project)
    integrity_counts = Counter(item.severity for item in integrity)
    severity_counts = Counter(item["severity"].strip().upper() for item in open_findings if item["severity"].strip())
    if severity_counts.get("CRITICAL"):
        suggested_focus = "Review open Critical findings before additional drafting."
    elif integrity_counts["ERROR"]:
        suggested_focus = "Repair structural integrity errors before making project-wide changes."
    elif any(item["status"].upper() == "BLOCKED" for item in open_obligations):
        suggested_focus = "Resolve or explicitly reschedule blocked obligations."
    elif severity_counts.get("MAJOR"):
        suggested_focus = "Review open Major findings and decide whether they block current drafting."
    elif unresolved:
        suggested_focus = "Decide which unresolved canon questions block current planning."
    elif open_obligations:
        suggested_focus = "Review the next open obligations against upcoming chapter plans."
    else:
        suggested_focus = "Choose the next author-approved planning or drafting task."

    return {
        "project": str(project),
        "title": field(bible, "Title") or project.name,
        "status": field(bible, "Status") or "UNRESOLVED",
        "canon_branch": field(bible, "Canon branch") or "UNRESOLVED",
        "obligations": {
            "open_or_blocked": len(open_obligations),
            "by_status": dict(Counter(item["status"].upper() for item in open_obligations)),
            "items": open_obligations,
        },
        "findings": {
            "open": len(open_findings),
            "by_severity": dict(severity_counts),
            "items": open_findings,
        },
        "unresolved_canon_questions": {"count": len(unresolved), "items": unresolved},
        "chapter_plans": {
            "records": chapter_records,
            "by_status": dict(chapter_counts),
            "declared_state": declared_chapter_state,
        },
        "integrity": {
            "errors": integrity_counts["ERROR"],
            "warnings": integrity_counts["WARN"],
            "items": [item.__dict__ for item in integrity],
        },
        "suggested_focus": suggested_focus,
        "limitations": [
            "Counts include only records in the recognised registers; free-form notes are not inferred.",
            "A suggested focus is a prioritisation aid, not an author decision.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path.cwd(), help="NovelForge project root (default: current directory)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    try:
        result = report(args.project)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"{result['title']} — {result['status']} (branch: {result['canon_branch']})")
    print(f"Open/blocked obligations: {result['obligations']['open_or_blocked']}")
    print(f"Open findings: {result['findings']['open']} {result['findings']['by_severity']}")
    print(f"Unresolved canon questions: {result['unresolved_canon_questions']['count']}")
    print(f"Chapter-plan records: {result['chapter_plans']['records']} {result['chapter_plans']['by_status']}")
    print(f"Integrity: {result['integrity']['errors']} error(s), {result['integrity']['warnings']} warning(s)")
    print(f"Suggested focus: {result['suggested_focus']}")
    if result["chapter_plans"]["declared_state"]:
        print(f"Chapter plans recorded in Bible: {result['chapter_plans']['declared_state']}")
    for item in result["obligations"]["items"]:
        print(f"  {item['file']}: {item['id']} {item['status']} — {item['window']}")
    for item in result["findings"]["items"]:
        print(f"  {item['file']}: {item['id']} {item['severity']} — {item['finding']}")
    for item in result["unresolved_canon_questions"]["items"]:
        print(f"  {item['file']}: {item['id']} {item['status']} — {item['question']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
