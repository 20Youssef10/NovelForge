---
description: Generate a local offline HTML dashboard of graph, obligations, timeline, and findings
argument-hint: "[output-html-path]"
---

Generate a self-contained offline project health dashboard.

1. Resolve `WORKSPACE`, `NOVEL`, and `BRANCH` via `workspace-manager`.
2. Run `python3 <NovelForge-install>/scripts/export_dashboard.py <project-root>` (or via `novel-orchestrator` `scripts/export_dashboard.py`) with optional `--output <path>`.
3. Open or report the generated local HTML file; it contains zero network calls or external assets.
4. Highlight any overloaded payoff chapters, open `Critical`/`Major` findings, and missing domains surfaced by the report.
