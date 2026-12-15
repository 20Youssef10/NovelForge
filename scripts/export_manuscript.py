#!/usr/bin/env python3
"""Assemble a clean reading manuscript and evaluate publication readiness without altering source files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from project_report import field, report


def natural_key(path: Path) -> tuple:
    parts = re.split(r"(\d+)", path.name)
    return tuple(int(p) if p.isdigit() else p.lower() for p in parts)


def strip_control_metadata(text: str, strip_meta: bool = True) -> str:
    """Optionally strip YAML frontmatter and NovelForge audit/end-state trailing blocks."""
    cleaned = text
    if cleaned.startswith("---\n"):
        end = cleaned.find("\n---\n", 3)
        if end != -1:
            cleaned = cleaned[end + 5:]
    if not strip_meta:
        return cleaned.strip()
    out_lines: list[str] = []
    skip_section = False
    control_headings = {"## end state", "## obligations", "## register", "## audit", "## approval", "## risks"}
    for line in cleaned.splitlines():
        heading = line.strip().lower()
        if heading.startswith("## "):
            skip_section = heading in control_headings
        if skip_section:
            continue
        if re.match(r"^\s*(?:ID|Status|Canon branch|POV|Time and place):\s*", line, re.IGNORECASE):
            continue
        out_lines.append(line)
    return "\n".join(out_lines).strip()


def collect_sources(project: Path, source_dir: str, branch: str) -> list[Path]:
    """Collect markdown prose files in natural order, filtering mismatched Canon branch tags."""
    base = project / source_dir
    if not base.is_dir():
        return []
    selected: list[Path] = []
    allowed_branches = {"MAIN", branch.upper()}
    for path in sorted(base.rglob("*.md"), key=natural_key):
        text = path.read_text(encoding="utf-8", errors="replace")
        declared = field(text, "Canon branch")
        if declared and declared.upper() not in allowed_branches:
            continue
        selected.append(path)
    return selected


def export_manuscript(
    project: Path,
    source_dir: str = "scenes",
    branch: str = "MAIN",
    strip_meta: bool = True,
) -> dict:
    project = project.resolve()
    health = report(project)
    sources = collect_sources(project, source_dir, branch)
    blockers: list[str] = []
    if health["findings"]["by_severity"].get("CRITICAL"):
        blockers.append(f"{health['findings']['by_severity']['CRITICAL']} open Critical finding(s)")
    if health["retcons"]["incomplete_migrations"]:
        blockers.append(f"{health['retcons']['incomplete_migrations']} incomplete retcon migration(s)")
    if health["pending_merges"]["count"]:
        blockers.append(f"{health['pending_merges']['count']} pending branch merge proposal(s)")
    qcheck = project / "quality-check.md"
    if qcheck.is_file() and re.search(r"^\s*(?:Verdict:\s*)?BLOCKED\b", qcheck.read_text(encoding="utf-8", errors="replace"), re.MULTILINE):
        blockers.append("quality-check.md verdict is BLOCKED")

    chunks: list[str] = [f"# {health['title']}\n"]
    total_words = 0
    included: list[dict] = []
    unresolved_hits: list[str] = []

    for src in sources:
        rel = src.relative_to(project).as_posix()
        raw = src.read_text(encoding="utf-8", errors="replace")
        body = strip_control_metadata(raw, strip_meta=strip_meta)
        words = len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ']+", body))
        if "UNRESOLVED" in body:
            unresolved_hits.append(rel)
        total_words += words
        included.append({"file": rel, "words": words})
        if body:
            chunks.append(body)

    if unresolved_hits:
        blockers.append(f"UNRESOLVED placeholder leaks in: {', '.join(unresolved_hits)}")

    return {
        "project": str(project),
        "title": health["title"],
        "branch": branch,
        "source_dir": source_dir,
        "included_files": included,
        "total_words": total_words,
        "blockers": blockers,
        "ready": not blockers and bool(included),
        "manuscript": "\n\n---\n\n".join(chunks) + "\n",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("--source-dir", default="scenes", help="directory of prose files relative to project (default: scenes)")
    parser.add_argument("--branch", default="MAIN", help="canon branch to assemble (default: MAIN)")
    parser.add_argument("--keep-meta", action="store_true", help="keep scene control headings")
    parser.add_argument("--output", type=Path, help="optional output Markdown file path")
    parser.add_argument("--require-clean", action="store_true", help="exit 1 if readiness blockers exist or no files included")
    parser.add_argument("--json", action="store_true", help="emit JSON report (omits full manuscript text unless --output unset)")
    args = parser.parse_args()

    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    try:
        result = export_manuscript(
            args.project,
            source_dir=args.source_dir,
            branch=args.branch,
            strip_meta=not args.keep_meta,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result["manuscript"], encoding="utf-8")

    if args.json:
        summary = {k: v for k, v in result.items() if k != "manuscript"}
        print(json.dumps(summary, indent=2))
    else:
        print(f"Export summary for {result['title']} (branch: {result['branch']}, source: {result['source_dir']})")
        print(f"Files included: {len(result['included_files'])}, words: {result['total_words']}, ready: {result['ready']}")
        for blocker in result["blockers"]:
            print(f"[BLOCKER] {blocker}")
        if args.output:
            print(f"Wrote clean manuscript to {args.output}")

    if args.require_clean and not result["ready"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
