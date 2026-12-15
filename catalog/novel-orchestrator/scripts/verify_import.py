#!/usr/bin/env python3
"""Verify import evidence quotes against source text files without modifying them."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_COLUMNS = ("ID", "Fact", "Source file", "Source lines", "Verbatim evidence")


def split_row(line: str) -> list[str]:
    content = line.strip()
    if content.startswith("|"):
        content = content[1:]
    if content.endswith("|"):
        content = content[:-1]
    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for char in content:
        if char == "|" and not escaped:
            cells.append("".join(current).replace(r"\|", "|").strip().strip("`"))
            current = []
        else:
            current.append(char)
        escaped = char == "\\" and not escaped
        if char != "\\":
            escaped = False
    if current:
        cells.append("".join(current).replace(r"\|", "|").strip().strip("`"))
    return cells


def evidence_rows(log: Path) -> tuple[list[dict[str, str | int]], list[str]]:
    try:
        lines = log.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return [], [f"cannot read extraction log: {exc}"]
    errors: list[str] = []
    records: list[dict[str, str | int]] = []
    seen: set[str] = set()
    found_register = False
    for index in range(len(lines) - 1):
        headers = split_row(lines[index])
        if not all(name in headers for name in REQUIRED_COLUMNS):
            continue
        separator = split_row(lines[index + 1])
        if len(separator) != len(headers) or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator):
            continue
        found_register = True
        columns = {name: headers.index(name) for name in REQUIRED_COLUMNS}
        row_index = index + 2
        while row_index < len(lines) and "|" in lines[row_index]:
            row = split_row(lines[row_index])
            row_index += 1
            if not row or not any(row):
                continue
            item = {key: (row[col].strip() if col < len(row) else "") for key, col in columns.items()}
            if not item["ID"] and not any(item[key] for key in REQUIRED_COLUMNS[1:]):
                continue
            record_id = str(item["ID"])
            if not record_id:
                errors.append(f"{log.name}:{row_index}: extraction row has no ID")
            elif record_id in seen:
                errors.append(f"{log.name}:{row_index}: duplicate extraction ID {record_id}")
            seen.add(record_id)
            try:
                start_end = str(item["Source lines"]).split("-", 1)
                start = int(start_end[0])
                end = int(start_end[1]) if len(start_end) == 2 else start
                if start < 1 or end < start:
                    raise ValueError
            except ValueError:
                start = end = 0
            records.append({
                "id": record_id,
                "fact": str(item["Fact"]),
                "source": str(item["Source file"]),
                "start": start,
                "end": end,
                "evidence": str(item["Verbatim evidence"]),
                "line": row_index,
            })
        break
    if not found_register and not errors:
        errors.append("extraction log has no evidence register with the required columns")
    return records, errors


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def verify(project: Path, source_root: Path) -> tuple[list[str], list[str], int]:
    log = project / "import" / "EXTRACTION_LOG.md"
    records, errors = evidence_rows(log)
    warnings: list[str] = []
    checked = 0
    if not records and not errors:
        warnings.append("no extraction records are present to verify")
    for record in records:
        location = f"{log.relative_to(project)}:{record['line']} [{record['id'] or 'no ID'}]"
        source_text = str(record["source"]).strip()
        evidence = str(record["evidence"]).strip()
        if not source_text or not evidence:
            warnings.append(f"{location}: source file or verbatim evidence is blank")
            continue
        rel = Path(source_text)
        candidate = (source_root / rel).resolve()
        root = source_root.resolve()
        if rel.is_absolute() or ".." in rel.parts or not candidate.is_relative_to(root):
            errors.append(f"{location}: source path must stay inside source root: {source_text!r}")
            continue
        try:
            text = candidate.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"{location}: cannot read UTF-8 source {source_text!r}: {exc}")
            continue
        start, end = int(record["start"]), int(record["end"])
        lines = text.splitlines()
        if not start or end > len(lines):
            errors.append(f"{location}: invalid source line range {start}-{end} for {len(lines)} lines")
            continue
        excerpt = "\n".join(lines[start - 1:end])
        if normalise(evidence) not in normalise(excerpt):
            errors.append(f"{location}: quoted evidence does not occur in {source_text}:{start}-{end}")
            continue
        checked += 1
    return errors, warnings, checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("--source-root", type=Path, help="root for paths in Source file (default: project root)")
    parser.add_argument("--strict", action="store_true", help="fail if any extraction has missing evidence")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    project = args.project.resolve()
    source_root = (args.source_root or project).resolve()
    errors, warnings, checked = verify(project, source_root)
    if args.strict:
        errors.extend(f"strict: {warning}" for warning in warnings)
    if args.json:
        print(json.dumps({"checked": checked, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for error in errors:
            print(f"[ERROR] {error}")
        for warning in warnings:
            print(f"[WARN] {warning}")
        if not errors and not warnings:
            print(f"Import evidence verified ({checked} extraction(s)).")
        elif not errors:
            print(f"Verified {checked} extraction(s) with {len(warnings)} incomplete citation(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
