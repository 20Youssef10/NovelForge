#!/usr/bin/env python3
"""Measure candidate Context Packet token usage against context-budget ceilings."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SCOPE_BUDGETS = {
    "scene": 8_000,
    "chapter": 20_000,
    "arc": 60_000,
    "novel": 120_000,
}


@dataclass(frozen=True)
class FileMeasure:
    file: str
    exists: bool
    prose_chars: int
    table_lines: int
    estimated_tokens: int


def estimate_file(project: Path, rel_path: Path) -> FileMeasure:
    """Estimate tokens using context-budget rules: chars/4 for prose, lines*12 for tables."""
    target = (project / rel_path).resolve()
    root = project.resolve()
    rel_display = rel_path.as_posix()
    if not target.is_relative_to(root) or not target.is_file():
        return FileMeasure(rel_display, False, 0, 0, 0)
    try:
        text = target.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return FileMeasure(rel_display, False, 0, 0, 0)

    prose_chars = 0
    table_lines = 0
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines += 1
        else:
            prose_chars += len(line) + 1

    tokens = math.ceil(prose_chars / 4) + (table_lines * 12)
    return FileMeasure(rel_display, True, prose_chars, table_lines, tokens)


def paths_from_packet(packet_path: Path, project: Path) -> list[Path]:
    """Extract unique project-relative .md file references from a Context Packet."""
    text = packet_path.read_text(encoding="utf-8", errors="replace")
    seen: list[Path] = []
    for ref in re.findall(r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.md)`", text):
        candidate = Path(ref)
        if candidate not in seen and (project / candidate).is_file():
            seen.append(candidate)
    return seen


def measure(project: Path, files: list[Path], scope: str = "scene", budget: int | None = None) -> dict:
    project = project.resolve()
    if not (project / "NOVEL_BIBLE.md").is_file():
        raise ValueError("project root has no NOVEL_BIBLE.md")
    limit = budget if budget is not None else SCOPE_BUDGETS[scope]
    items = [estimate_file(project, f) for f in files]
    total = sum(item.estimated_tokens for item in items)
    missing = [item.file for item in items if not item.exists]
    ratio = (total / limit) if limit > 0 else 0.0
    if total > limit:
        status = "OVER_BUDGET"
    elif ratio >= 0.8:
        status = "NEAR_LIMIT"
    else:
        status = "WITHIN_BUDGET"
    return {
        "project": str(project),
        "scope": scope,
        "budget": limit,
        "estimated_tokens": total,
        "utilization_pct": round(ratio * 100, 1),
        "status": status,
        "missing_files": missing,
        "files": [asdict(item) for item in items],
        "notes": [
            "Estimates treat chars/4 + table_lines*12 as a floor; JSON, YAML, and dense tables inflate.",
            "If status is NEAR_LIMIT or OVER_BUDGET, defer ranks 10 to 6 before cutting ranks 1 to 5.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("--scope", choices=sorted(SCOPE_BUDGETS), default="scene", help="context budget scope")
    parser.add_argument("--budget", type=int, help="override token budget ceiling")
    parser.add_argument("--packet", type=Path, help="Context Packet or Budget markdown file whose cited .md paths to measure")
    parser.add_argument("--files", nargs="*", type=Path, default=[], help="project-relative file paths to measure")
    parser.add_argument("--strict", action="store_true", help="exit 1 if OVER_BUDGET or files are missing")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    if args.budget is not None and args.budget <= 0:
        parser.error("--budget must be positive")

    project = args.project.resolve()
    targets: list[Path] = list(args.files)
    if args.packet:
        if args.packet.is_absolute():
            packet = args.packet
        elif (project / args.packet).is_file():
            packet = project / args.packet
        else:
            packet = args.packet.resolve()
        if not packet.is_file():
            print(f"error: packet file not found: {packet}", file=sys.stderr)
            return 2
        for path in paths_from_packet(packet, project):
            if path not in targets:
                targets.append(path)

    if not targets:
        targets = [Path("NOVEL_BIBLE.md")]

    try:
        result = measure(project, targets, scope=args.scope, budget=args.budget)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"Context budget ({result['scope']}): {result['estimated_tokens']} / {result['budget']} "
            f"tokens ({result['utilization_pct']}%) — {result['status']}"
        )
        for item in result["files"]:
            marker = "" if item["exists"] else " [MISSING]"
            print(
                f"  {item['file']}: {item['estimated_tokens']} tok "
                f"(prose {item['prose_chars']} chars, {item['table_lines']} table lines){marker}"
            )
        for note in result["notes"]:
            print(f"Note: {note}")

    if args.strict and (result["status"] == "OVER_BUDGET" or result["missing_files"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
