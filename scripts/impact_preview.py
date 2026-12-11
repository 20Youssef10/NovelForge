#!/usr/bin/env python3
"""Build a read-only, graph-led preview of records affected by a canon change."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path

from check_project import tables

ID_RE = re.compile(r"[A-Z][A-Z0-9]*-\d+", re.IGNORECASE)
EXCLUDED_DIRS = {".git", ".agents", ".opencode", ".gemini"}


@dataclass(frozen=True)
class FileHit:
    file: str
    line: int
    identifiers: list[str]
    excerpt: str


def graph_data(project: Path, branch: str) -> tuple[dict[str, str], dict[str, set[str]]]:
    node_names: dict[str, str] = {}
    adjacency: dict[str, set[str]] = {}
    node_file = project / "graph" / "NODES.md"
    if node_file.is_file():
        for header, rows in tables(node_file):
            if not {"ID", "Name"}.issubset(header):
                continue
            for _, row in rows:
                id_col, name_col = header.index("ID"), header.index("Name")
                if id_col >= len(row) or not ID_RE.fullmatch(row[id_col]):
                    continue
                node_id = row[id_col].upper()
                name = row[name_col].strip() if name_col < len(row) else ""
                node_names[node_id] = name

    edge_file = project / "graph" / "EDGES.md"
    if edge_file.is_file():
        for header, rows in tables(edge_file):
            if not {"From", "To", "Status"}.issubset(header):
                continue
            from_col, to_col, status_col = (header.index(name) for name in ("From", "To", "Status"))
            branch_col = header.index("Branch") if "Branch" in header else None
            for _, row in rows:
                if max(from_col, to_col, status_col) >= len(row):
                    continue
                source, target, status = (row[i].strip().upper() for i in (from_col, to_col, status_col))
                edge_branch = row[branch_col].strip().upper() if branch_col is not None and branch_col < len(row) else ""
                branch_allowed = not edge_branch or edge_branch in {"MAIN", branch.upper()}
                if status == "ACTIVE" and branch_allowed and ID_RE.fullmatch(source) and ID_RE.fullmatch(target):
                    adjacency.setdefault(source, set()).add(target)
                    adjacency.setdefault(target, set()).add(source)
    return node_names, adjacency


def related_ids(target: str, adjacency: dict[str, set[str]], depth: int) -> dict[str, int]:
    distances = {target: 0}
    queue = deque([target])
    while queue:
        current = queue.popleft()
        if distances[current] >= depth:
            continue
        for neighbour in sorted(adjacency.get(current, ())):
            if neighbour not in distances:
                distances[neighbour] = distances[current] + 1
                queue.append(neighbour)
    return distances


def find_files(project: Path, ids: set[str], names: dict[str, str]) -> list[FileHit]:
    patterns = {
        node_id: [re.compile(rf"(?<![\w-]){re.escape(node_id)}(?![\w-])", re.IGNORECASE)]
        for node_id in ids
    }
    for node_id, name in names.items():
        if node_id in ids and len(name) >= 4:
            patterns[node_id].append(re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE))
    hits: list[FileHit] = []
    root = project.resolve()
    for path in sorted(project.rglob("*.md")):
        if not path.is_file() or any(part in EXCLUDED_DIRS for part in path.relative_to(project).parts):
            continue
        if not path.resolve().is_relative_to(root):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            matches = sorted({
                node_id for node_id, alternatives in patterns.items()
                if any(pattern.search(line) for pattern in alternatives)
            })
            if matches:
                excerpt = line.strip()
                if len(excerpt) > 240:
                    excerpt = excerpt[:237] + "..."
                hits.append(FileHit(path.relative_to(project).as_posix(), line_number, matches, excerpt))
    return hits


def preview(project: Path, target: str, depth: int = 2, branch: str = "MAIN") -> dict:
    project = project.resolve()
    if not (project / "NOVEL_BIBLE.md").is_file():
        raise ValueError("project root has no NOVEL_BIBLE.md")
    target = target.upper()
    if not ID_RE.fullmatch(target):
        raise ValueError(f"invalid target ID: {target!r}")
    names, adjacency = graph_data(project, branch)
    distances = related_ids(target, adjacency, depth)
    related_names = {node_id: names[node_id] for node_id in distances if names.get(node_id)}
    hits = find_files(project, set(distances), related_names)
    return {
        "target": target,
        "target_name": names.get(target),
        "target_registered": target in names,
        "branch": branch,
        "depth": depth,
        "related_entities": [
            {"id": node_id, "name": names.get(node_id), "distance": distance}
            for node_id, distance in sorted(distances.items(), key=lambda item: (item[1], item[0]))
        ],
        "file_hits": [asdict(hit) for hit in hits],
        "limitations": [
            "This is a graph and exact-reference preview, not a complete semantic impact analysis.",
            "Review each cited record and complete CHANGE_IMPACT.md with the relevant specialist skills.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("target_id", help="stable entity ID to preview")
    parser.add_argument("--depth", type=int, default=2, help="active graph hops (0-5, default: 2)")
    parser.add_argument("--branch", default="MAIN", help="graph branch to analyse (default: MAIN)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    if not 0 <= args.depth <= 5:
        parser.error("--depth must be between 0 and 5")
    try:
        result = preview(args.project, args.target_id, args.depth, args.branch)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    name = f" ({result['target_name']})" if result["target_name"] else ""
    print(f"Impact preview for {result['target']}{name} on branch {result['branch']}")
    if not result["target_registered"]:
        print("Warning: target ID is not in the graph; only exact ID references were searched.")
    for entity in result["related_entities"]:
        print(f"  depth {entity['distance']}: {entity['id']} — {entity['name'] or '(name not registered)'}")
    print("Referenced records:")
    for hit in result["file_hits"]:
        print(f"  {hit['file']}:{hit['line']} [{', '.join(hit['identifiers'])}] {hit['excerpt']}")
    for note in result["limitations"]:
        print(f"Note: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
