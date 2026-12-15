#!/usr/bin/env python3
"""Generate a self-contained, offline HTML project health dashboard."""

from __future__ import annotations

import argparse
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from check_project import parse_chapter_window, tables
from project_report import report


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def build_dashboard_data(project: Path) -> dict:
    summary = report(project)
    nodes: list[dict] = []
    edges: list[dict] = []

    nodes_file = project / "graph" / "NODES.md"
    if nodes_file.is_file():
        for header, rows in tables(nodes_file):
            if "ID" not in header:
                continue
            for _, row in rows:
                item = {h: (row[i] if i < len(row) else "") for i, h in enumerate(header)}
                if item.get("ID"):
                    nodes.append(item)
            break

    edges_file = project / "graph" / "EDGES.md"
    if edges_file.is_file():
        for header, rows in tables(edges_file):
            if not {"From", "To"}.issubset(header):
                continue
            for _, row in rows:
                item = {h: (row[i] if i < len(row) else "") for i, h in enumerate(header)}
                if item.get("From") and item.get("To"):
                    edges.append(item)
            break

    chapter_loads: dict[int, list[str]] = defaultdict(list)
    for item in summary["obligations"]["items"]:
        for ch in parse_chapter_window(item["window"]):
            chapter_loads[ch].append(item["id"])

    return {
        "summary": summary,
        "nodes": nodes,
        "edges": edges,
        "chapter_loads": [{"chapter": ch, "ids": ids, "count": len(ids)} for ch, ids in sorted(chapter_loads.items())],
    }


def render_html(data: dict) -> str:
    s = data["summary"]
    loads = data["chapter_loads"]
    max_load = max((item["count"] for item in loads), default=1)

    load_bars = "".join(
        f'<div class="bar-row"><span class="bar-label">Ch {item["chapter"]}</span>'
        f'<div class="bar-track"><div class="bar-fill {"overload" if item["count"] >= 3 else ""}" '
        f'style="width:{int(item["count"] / max_load * 100)}%"></div></div>'
        f'<span class="bar-val">{item["count"]} ({_esc(", ".join(item["ids"]))})</span></div>'
        for item in loads
    ) or "<p class='muted'>No chapter-windowed obligations recorded.</p>"

    finding_rows = "".join(
        f"<tr><td>{_esc(f['id'])}</td><td><span class='badge sev-{_esc(f['severity'].lower())}'>"
        f"{_esc(f['severity'])}</span></td><td>{_esc(f['finding'])}</td><td><code>{_esc(f['file'])}</code></td></tr>"
        for f in s["findings"]["items"]
    ) or "<tr><td colspan='4' class='muted'>No open findings.</td></tr>"

    unresolved_rows = "".join(
        f"<tr><td>{_esc(u['id'])}</td><td>{_esc(u['status'])}</td><td>{_esc(u['question'])}</td></tr>"
        for u in s["unresolved_canon_questions"]["items"]
    ) or "<tr><td colspan='3' class='muted'>No open canon questions.</td></tr>"

    node_rows = "".join(
        f"<tr><td>{_esc(n.get('ID', ''))}</td><td>{_esc(n.get('Type', ''))}</td>"
        f"<td>{_esc(n.get('Name', ''))}</td><td>{_esc(n.get('Canon state', ''))}</td></tr>"
        for n in data["nodes"]
    ) or "<tr><td colspan='4' class='muted'>No graph nodes recorded (`graph/NODES.md`).</td></tr>"

    edge_rows = "".join(
        f"<tr><td>{_esc(e.get('From', ''))}</td><td>{_esc(e.get('Relation', ''))}</td>"
        f"<td>{_esc(e.get('To', ''))}</td><td>{_esc(e.get('Status', ''))}</td></tr>"
        for e in data["edges"]
    ) or "<tr><td colspan='4' class='muted'>No graph edges recorded (`graph/EDGES.md`).</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{_esc(s['title'])} — NovelForge Dashboard</title>
<style>
  :root {{ --bg:#161513; --card:#211f1c; --ink:#efe9df; --muted:#9e9689; --accent:#d2622f; --warn:#e3a84f; --bad:#d9534f; --line:#332f29; }}
  body {{ margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--ink); line-height:1.5; }}
  main {{ max-width:1080px; margin:0 auto; padding:24px; }}
  h1,h2 {{ margin:0 0 12px; font-weight:600; }}
  .meta {{ color:var(--muted); margin-bottom:20px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-bottom:24px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }}
  .kpi {{ font-size:1.75rem; font-weight:700; color:var(--accent); }}
  .panel {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px; margin-bottom:18px; }}
  table {{ width:100%; border-collapse:collapse; font-size:0.92rem; }}
  th,td {{ text-align:left; padding:8px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ color:var(--muted); font-weight:600; }}
  .bar-row {{ display:grid; grid-template-columns:64px 1fr 220px; gap:10px; align-items:center; margin:8px 0; }}
  .bar-track {{ background:#2c2925; height:12px; border-radius:6px; overflow:hidden; }}
  .bar-fill {{ background:var(--accent); height:100%; }}
  .bar-fill.overload {{ background:var(--bad); }}
  .badge {{ padding:2px 8px; border-radius:999px; font-size:0.8rem; background:#2f2b26; }}
  .sev-critical {{ background:#5a1f1f; color:#ffd6d6; }}
  .sev-major {{ background:#5a3d1a; color:#ffe6c2; }}
  .muted {{ color:var(--muted); }}
</style>
</head>
<body>
<main>
  <h1>{_esc(s['title'])}</h1>
  <div class="meta">Status: <strong>{_esc(s['status'])}</strong> · Branch: <strong>{_esc(s['canon_branch'])}</strong> · Suggested focus: {_esc(s['suggested_focus'])}</div>
  <section class="grid">
    <div class="card"><div class="muted">Open obligations</div><div class="kpi">{s['obligations']['open_or_blocked']}</div></div>
    <div class="card"><div class="muted">Open findings</div><div class="kpi">{s['findings']['open']}</div></div>
    <div class="card"><div class="muted">Unresolved canon</div><div class="kpi">{s['unresolved_canon_questions']['count']}</div></div>
    <div class="card"><div class="muted">Incomplete retcons</div><div class="kpi">{s['retcons']['incomplete_migrations']}</div></div>
    <div class="card"><div class="muted">Active mysteries</div><div class="kpi">{s['active_mysteries']['count']}</div></div>
    <div class="card"><div class="muted">Integrity warnings</div><div class="kpi">{s['integrity']['warnings']}</div></div>
  </section>
  <section class="panel"><h2>Payoff Obligation Load by Chapter</h2>{load_bars}</section>
  <section class="panel"><h2>Open Findings</h2><table><thead><tr><th>ID</th><th>Severity</th><th>Finding</th><th>Source</th></tr></thead><tbody>{finding_rows}</tbody></table></section>
  <section class="panel"><h2>Unresolved Canon Questions</h2><table><thead><tr><th>ID</th><th>Status</th><th>Question</th></tr></thead><tbody>{unresolved_rows}</tbody></table></section>
  <section class="panel"><h2>Narrative Graph Nodes ({len(data['nodes'])})</h2><table><thead><tr><th>ID</th><th>Type</th><th>Name</th><th>Canon state</th></tr></thead><tbody>{node_rows}</tbody></table></section>
  <section class="panel"><h2>Narrative Graph Edges ({len(data['edges'])})</h2><table><thead><tr><th>From</th><th>Relation</th><th>To</th><th>Status</th></tr></thead><tbody>{edge_rows}</tbody></table></section>
</main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("--output", type=Path, help="destination HTML path (default: <project>/DASHBOARD.html)")
    parser.add_argument("--json", action="store_true", help="emit dashboard data JSON without writing HTML")
    args = parser.parse_args()

    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    project = args.project.resolve()
    try:
        data = build_dashboard_data(project)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    out = args.output or (project / "DASHBOARD.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html(data), encoding="utf-8")
    print(f"Wrote offline NovelForge dashboard to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
