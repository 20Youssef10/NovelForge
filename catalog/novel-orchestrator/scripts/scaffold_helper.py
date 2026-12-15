#!/usr/bin/env python3
"""Allocate next unique stable IDs and non-destructively scaffold project records."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PREFIX_PATHS = {
    "C": ("canon/facts.md",),
    "RC": ("canon/retcons.md",),
    "U": ("canon/unresolved.md",),
    "O": ("obligations/INDEX.md", "obligations/OBLIGATION.md"),
    "FS": ("foreshadowing/",),
    "F": ("quality/FINDINGS.md",),
    "M": ("mysteries/",),
    "T": ("timeline/",),
    "R": ("characters/RELATIONSHIP.md",),
}


def next_ids(project: Path) -> dict[str, str]:
    """Scan existing project records and return the next unused ID per canonical prefix."""
    project = project.resolve()
    if not (project / "NOVEL_BIBLE.md").is_file():
        raise ValueError("project root has no NOVEL_BIBLE.md")

    allocated: dict[str, str] = {}
    for prefix, locations in PREFIX_PATHS.items():
        pat = re.compile(rf"\b{re.escape(prefix)}-(\d+)\b", re.IGNORECASE)
        highest = 0
        for rel in locations:
            target = project / rel.rstrip("/")
            files = [target] if target.is_file() else (sorted(target.rglob("*.md")) if target.is_dir() else [])
            for path in files:
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                for num in pat.findall(text):
                    highest = max(highest, int(num))
        allocated[prefix] = f"{prefix}-{highest + 1:03d}"
    return allocated


def add_record(project: Path, templates_root: Path, kind: str, slug: str, branch: str = "MAIN") -> Path:
    """Create a new chapter, scene, character, or branch record without clobbering existing files."""
    mapping = {
        "chapter": (templates_root / "chapters" / "CHAPTER_PLAN.md", project / "chapters" / f"{slug}.md"),
        "scene": (templates_root / "scenes" / "SCENE.md", project / "scenes" / f"{slug}.md"),
        "character": (templates_root / "characters" / "CHARACTER.md", project / "characters" / f"{slug}.md"),
        "branch": (templates_root / "versions" / "BRANCH.md", project / "versions" / f"{slug}.md"),
    }
    if kind not in mapping:
        raise ValueError(f"unsupported record kind {kind!r}")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", slug):
        raise ValueError(f"invalid record filename slug {slug!r}")
    template_path, dest_path = mapping[kind]
    if not template_path.is_file():
        raise ValueError(f"template not found: {template_path}")
    if dest_path.exists():
        raise FileExistsError(f"refusing to overwrite existing file: {dest_path}")

    content = template_path.read_text(encoding="utf-8")
    content = re.sub(r"^(Canon branch:).*$", rf"\1 {branch}", content, count=1, flags=re.MULTILINE)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_text(content, encoding="utf-8")
    return dest_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    ids_cmd = sub.add_parser("next-ids", help="compute next unused canonical IDs")
    ids_cmd.add_argument("project", type=Path, help="NovelForge project root")
    ids_cmd.add_argument("--json", action="store_true", help="emit JSON")

    add_cmd = sub.add_parser("add", help="create a new record from templates/project without overwriting")
    add_cmd.add_argument("project", type=Path, help="NovelForge project root")
    add_cmd.add_argument("kind", choices=["chapter", "scene", "character", "branch"], help="record type")
    add_cmd.add_argument("slug", help="filename stem without .md (e.g. ch-04 or wenna)")
    add_cmd.add_argument("--branch", default="MAIN", help="canon branch tag (default: MAIN)")
    add_cmd.add_argument("--templates", type=Path, help="path to templates/project directory")

    args = parser.parse_args()
    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2

    if args.command == "next-ids":
        try:
            result = next_ids(args.project)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            for prefix, next_id in result.items():
                print(f"{prefix}: {next_id}")
        return 0

    templates_root = args.templates or (Path(__file__).resolve().parent.parent / "templates" / "project")
    try:
        created = add_record(args.project, templates_root, args.kind, args.slug, branch=args.branch)
    except (ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Created {created}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
