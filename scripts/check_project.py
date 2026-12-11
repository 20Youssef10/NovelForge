#!/usr/bin/env python3
"""Check structural integrity of a NovelForge project without changing it."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ID_RE = re.compile(r"[A-Z][A-Z0-9]*-\d+", re.IGNORECASE)
OBLIGATION_STATUSES = {"OPEN", "FULFILLED", "TRANSFORMED", "ABANDONED", "BLOCKED"}
EDGE_STATUSES = {"ACTIVE", "RETIRED", "CONTRADICTED"}


@dataclass(frozen=True)
class Finding:
    severity: str
    location: str
    message: str


def cells(line: str) -> list[str]:
    """Split a Markdown table row, respecting escaped pipes."""
    content = line.strip()
    if content.startswith("|"):
        content = content[1:]
    if content.endswith("|"):
        content = content[:-1]
    out: list[str] = []
    current: list[str] = []
    escaped = False
    for char in content:
        if char == "|" and not escaped:
            out.append("".join(current).replace(r"\|", "|").strip().strip("`"))
            current = []
        else:
            current.append(char)
        escaped = char == "\\" and not escaped
        if char != "\\":
            escaped = False
    if current:
        out.append("".join(current).replace(r"\|", "|").strip().strip("`"))
    return out


def tables(path: Path) -> list[tuple[list[str], list[tuple[int, list[str]]]]]:
    """Return Markdown tables as headers and (line number, cells) rows."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return []
    result = []
    index = 0
    while index + 1 < len(lines):
        if "|" not in lines[index] or "|" not in lines[index + 1]:
            index += 1
            continue
        header = cells(lines[index])
        separator = cells(lines[index + 1])
        if not header or len(header) != len(separator) or not all(
            re.fullmatch(r":?-{3,}:?", c) for c in separator
        ):
            index += 1
            continue
        rows = []
        index += 2
        while index < len(lines) and "|" in lines[index]:
            row = cells(lines[index])
            if row and any(row):
                rows.append((index + 1, row))
            index += 1
        result.append((header, rows))
    return result


def add(findings: list[Finding], severity: str, root: Path, path: Path, line: int | None, message: str) -> None:
    rel = path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
    location = f"{rel}:{line}" if line else rel
    findings.append(Finding(severity, location, message))


def check_project(project: Path) -> list[Finding]:
    project = project.resolve()
    findings: list[Finding] = []
    bible = project / "NOVEL_BIBLE.md"
    if not bible.is_file():
        findings.append(Finding("ERROR", "NOVEL_BIBLE.md", "Project marker is missing; select the project root."))
        return findings

    nodes_file = project / "graph" / "NODES.md"
    edges_file = project / "graph" / "EDGES.md"
    node_ids: set[str] = set()
    graph_dir = project / "graph"
    if graph_dir.is_dir() and not nodes_file.is_file():
        add(findings, "WARN", project, graph_dir, None, "Graph directory exists but NODES.md is missing.")
    if graph_dir.is_dir() and not edges_file.is_file():
        add(findings, "WARN", project, graph_dir, None, "Graph directory exists but EDGES.md is missing.")
    if nodes_file.is_file():
        try:
            node_text = nodes_file.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            add(findings, "ERROR", project, nodes_file, None, f"Cannot read graph node register: {exc}")
        else:
            for line_number, line in enumerate(node_text.splitlines(), 1):
                match = re.match(r"\s*-\s*ID:\s*(`?)([A-Za-z][A-Za-z0-9]*-\d+)\1\s*$", line)
                if match:
                    node_ids.add(match.group(2).upper())
            seen: set[str] = set()
            for header, rows in tables(nodes_file):
                if "ID" not in header:
                    continue
                id_col = header.index("ID")
                for line_number, row in rows:
                    value = row[id_col].strip() if id_col < len(row) else ""
                    if not ID_RE.fullmatch(value):
                        continue
                    value = value.upper()
                    if value in seen:
                        add(findings, "ERROR", project, nodes_file, line_number, f"Duplicate graph node ID {value}.")
                    seen.add(value)
                    node_ids.add(value)
    if nodes_file.is_file() and not node_ids:
        add(findings, "WARN", project, nodes_file, None, "NODES.md exists but contains no readable node IDs.")

    if edges_file.is_file():
        if not node_ids:
            add(findings, "WARN", project, edges_file, None, "Edges exist but no graph node IDs could be read; endpoint checks skipped.")
        for header, rows in tables(edges_file):
            required = ("From", "To", "Status")
            if not all(name in header for name in required):
                continue
            from_col, to_col, status_col = (header.index(name) for name in required)
            for line_number, row in rows:
                values = [row[i].strip().upper() if i < len(row) else "" for i in (from_col, to_col, status_col)]
                source, target, status = values
                if not source and not target and not status:
                    continue
                if not ID_RE.fullmatch(source):
                    add(findings, "ERROR", project, edges_file, line_number, f"Invalid edge source ID {source!r}.")
                elif node_ids and source not in node_ids:
                    add(findings, "ERROR", project, edges_file, line_number, f"Edge source {source} has no node.")
                if not ID_RE.fullmatch(target):
                    add(findings, "ERROR", project, edges_file, line_number, f"Invalid edge target ID {target!r}.")
                elif node_ids and target not in node_ids:
                    add(findings, "ERROR", project, edges_file, line_number, f"Edge target {target} has no node.")
                if status and status not in EDGE_STATUSES:
                    add(findings, "ERROR", project, edges_file, line_number, f"Unknown edge status {status!r}.")

    obligations = project / "obligations" / "INDEX.md"
    obligations_dir = project / "obligations"
    if obligations_dir.is_dir() and not obligations.is_file():
        add(findings, "WARN", project, obligations_dir, None, "Obligations directory exists but INDEX.md is missing.")
    if obligations.is_file():
        for header, rows in tables(obligations):
            if not {"ID", "Status"}.issubset(header):
                continue
            id_col, status_col = header.index("ID"), header.index("Status")
            seen: set[str] = set()
            for line_number, row in rows:
                obligation_id = row[id_col].strip().upper() if id_col < len(row) else ""
                status = row[status_col].strip().upper() if status_col < len(row) else ""
                if not obligation_id and not status:
                    continue
                if not re.fullmatch(r"O-\d+", obligation_id):
                    add(findings, "ERROR", project, obligations, line_number, f"Invalid obligation ID {obligation_id!r}.")
                elif obligation_id in seen:
                    add(findings, "ERROR", project, obligations, line_number, f"Duplicate obligation ID {obligation_id}.")
                seen.add(obligation_id)
                if status not in OBLIGATION_STATUSES:
                    add(findings, "ERROR", project, obligations, line_number, f"Unknown obligation status {status!r}.")

    settings = project / "PROJECT_SETTINGS.md"
    if settings.is_file():
        try:
            text = settings.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            add(findings, "ERROR", project, settings, None, f"Cannot read project settings: {exc}")
        else:
            match = re.search(r"^Approval strictness:\s*(\S.*)$", text, re.MULTILINE | re.IGNORECASE)
            if match:
                value = match.group(1).strip().split()[0].strip("`").upper()
                if value not in {"STRICT", "STANDARD", "PERMISSIVE", "UNRESOLVED"}:
                    add(findings, "ERROR", project, settings, None, f"Unknown approval strictness {value!r}.")
            else:
                add(findings, "WARN", project, settings, None, "Approval strictness is not recorded.")

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path.cwd(), help="NovelForge project root (default: current directory)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    findings = check_project(args.project)
    if args.json:
        print(json.dumps([asdict(finding) for finding in findings], indent=2))
    elif findings:
        for finding in findings:
            print(f"[{finding.severity}] {finding.location}: {finding.message}")
    else:
        print("Project integrity check passed; no structural issues found.")
    errors = sum(f.severity == "ERROR" or (args.strict and f.severity == "WARN") for f in findings)
    if not errors and not args.json:
        print(f"Checked {len(findings)} finding(s); {sum(f.severity == 'WARN' for f in findings)} warning(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
