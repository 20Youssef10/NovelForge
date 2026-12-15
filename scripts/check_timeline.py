#!/usr/bin/env python3
"""Check timeline ordering DAG cycles, dangling event links, and knowledge order."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from pathlib import Path

from check_project import tables

EVENT_ID_RE = re.compile(r"\bT-\d+\b", re.IGNORECASE)


@dataclass(frozen=True)
class TimelineFinding:
    severity: str
    location: str
    message: str


def parse_events(project: Path, branch: str = "MAIN") -> dict[str, dict]:
    """Parse timeline/*.md event blocks keyed by uppercase T-### ID."""
    timeline_dir = project / "timeline"
    if not timeline_dir.is_dir():
        return {}
    events: dict[str, dict] = {}
    for path in sorted(timeline_dir.rglob("*.md")):
        rel = path.relative_to(project).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        current: dict | None = None
        for line_no, line in enumerate(text.splitlines(), 1):
            id_match = re.match(r"^\s*-\s*ID:\s*(`?)(T-\d+)\1\b", line, re.IGNORECASE)
            if id_match:
                eid = id_match.group(2).upper()
                current = {
                    "id": eid,
                    "file": rel,
                    "line": line_no,
                    "branch": "MAIN",
                    "precedes": set(),
                    "follows": set(),
                    "chapters": set(),
                }
                events[eid] = current
                continue
            if current is None:
                continue
            bmatch = re.match(r"^\s*-?\s*Canon branch:\s*(.+)$", line, re.IGNORECASE)
            if bmatch:
                val = bmatch.group(1).strip().strip("`")
                if val and " / " not in val:
                    current["branch"] = val.upper()
            cmatch = re.match(r"^\s*Caused by:\s*(.+)$", line, re.IGNORECASE)
            if cmatch:
                for ref in EVENT_ID_RE.findall(cmatch.group(1)):
                    current["follows"].add(ref.upper())
            causes_match = re.match(r"^\s*Causes:\s*(.+)$", line, re.IGNORECASE)
            if causes_match:
                for ref in EVENT_ID_RE.findall(causes_match.group(1)):
                    current["precedes"].add(ref.upper())
            ord_match = re.match(r"^\s*Ordering constraints:\s*(.+)$", line, re.IGNORECASE)
            if ord_match:
                clause = ord_match.group(1)
                for m in re.finditer(r"(?:must\s+precede|precedes|before)\s+(T-\d+)", clause, re.IGNORECASE):
                    current["precedes"].add(m.group(1).upper())
                for m in re.finditer(r"(?:must\s+follow|follows|after)\s+(T-\d+)", clause, re.IGNORECASE):
                    current["follows"].add(m.group(1).upper())
            pres_match = re.match(r"^\s*Presented in chapter[^:]*:\s*(.+)$", line, re.IGNORECASE)
            if pres_match:
                for ch in re.findall(r"Chapter\s+(\d+)", pres_match.group(1), re.IGNORECASE):
                    current["chapters"].add(int(ch))

    allowed = {"MAIN", branch.upper()}
    return {eid: ev for eid, ev in events.items() if ev["branch"] in allowed}


def detect_cycle(adjacency: dict[str, set[str]]) -> list[str] | None:
    """Return a cycle path [A, B, ..., A] if directed graph is cyclic, else None."""
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    parent: dict[str, str] = {}

    def dfs(node: str) -> list[str] | None:
        state[node] = 1
        for nxt in sorted(adjacency.get(node, ())):
            if nxt not in adjacency:
                continue
            if state.get(nxt, 0) == 0:
                parent[nxt] = node
                cycle = dfs(nxt)
                if cycle:
                    return cycle
            elif state.get(nxt) == 1:
                path = [nxt, node]
                cur = node
                while cur != nxt and cur in parent:
                    cur = parent[cur]
                    path.append(cur)
                path.reverse()
                return path
        state[node] = 2
        return None

    for node in sorted(adjacency):
        if state.get(node, 0) == 0:
            cycle = dfs(node)
            if cycle:
                return cycle
    return None


def check_timeline(project: Path, branch: str = "MAIN") -> dict:
    project = project.resolve()
    if not (project / "NOVEL_BIBLE.md").is_file():
        raise ValueError("project root has no NOVEL_BIBLE.md")

    events = parse_events(project, branch=branch)
    findings: list[TimelineFinding] = []
    adjacency: dict[str, set[str]] = {eid: set() for eid in events}

    for eid, ev in events.items():
        loc = f"{ev['file']}:{ev['line']}"
        for target in sorted(ev["precedes"]):
            if target == eid:
                findings.append(TimelineFinding("ERROR", loc, f"Event {eid} cannot precede itself."))
            elif target not in events:
                findings.append(TimelineFinding("WARN", loc, f"Event {eid} references missing target event {target}."))
            else:
                adjacency[eid].add(target)
        for src in sorted(ev["follows"]):
            if src == eid:
                findings.append(TimelineFinding("ERROR", loc, f"Event {eid} cannot follow itself."))
            elif src not in events:
                findings.append(TimelineFinding("WARN", loc, f"Event {eid} references missing source event {src}."))
            else:
                adjacency[src].add(eid)

    cycle = detect_cycle(adjacency)
    if cycle:
        findings.append(TimelineFinding("ERROR", "timeline/EVENT.md", f"Temporal/causal cycle detected: {' -> '.join(cycle)}."))

    # Topological order of events when acyclic
    topo: list[str] = []
    if not cycle:
        indeg = {eid: 0 for eid in adjacency}
        for src, dsts in adjacency.items():
            for dst in dsts:
                indeg[dst] += 1
        queue = deque(sorted(eid for eid, deg in indeg.items() if deg == 0))
        while queue:
            cur = queue.popleft()
            topo.append(cur)
            for nxt in sorted(adjacency[cur]):
                indeg[nxt] -= 1
                if indeg[nxt] == 0:
                    queue.append(nxt)

    # Check knowledge ledger acquisition points
    ledger = project / "knowledge" / "LEDGER.md"
    if ledger.is_file():
        for header, rows in tables(ledger):
            if "Acquired at" not in header:
                continue
            acq_col = header.index("Acquired at")
            ent_col = header.index("Entity") if "Entity" in header else 0
            fact_col = header.index("Fact") if "Fact" in header else 2
            for line_no, row in rows:
                entity = row[ent_col].strip() if ent_col < len(row) else ""
                fact = row[fact_col].strip() if fact_col < len(row) else ""
                acq = row[acq_col].strip() if acq_col < len(row) else ""
                if (entity or fact) and not acq:
                    findings.append(
                        TimelineFinding(
                            "WARN",
                            f"knowledge/LEDGER.md:{line_no}",
                            f"Knowledge entry for {entity or '(entity)'} has no acquisition point.",
                        )
                    )
            break

    return {
        "project": str(project),
        "branch": branch,
        "event_count": len(events),
        "chronological_order": topo,
        "findings": [asdict(f) for f in findings],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("--branch", default="MAIN", help="canon branch to check (default: MAIN)")
    parser.add_argument("--strict", action="store_true", help="treat WARN findings as failures")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    try:
        result = check_timeline(args.project, branch=args.branch)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Timeline check on branch {result['branch']}: {result['event_count']} event(s)")
        if result["chronological_order"]:
            print(f"Topological event order: {' -> '.join(result['chronological_order'])}")
        for item in result["findings"]:
            print(f"[{item['severity']}] {item['location']}: {item['message']}")
    errors = sum(
        1 for item in result["findings"]
        if item["severity"] == "ERROR" or (args.strict and item["severity"] == "WARN")
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
