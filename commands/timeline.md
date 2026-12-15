---
description: Check chronological ordering, causal cycles, ages, and knowledge acquisition points
argument-hint: "[branch]"
---

Check timeline integrity and chronology without modifying canon.

1. Load `timeline` and resolve active branch.
2. When available, run `python3 <NovelForge-install>/scripts/check_timeline.py <project-root> --branch <branch>` (or via `novel-orchestrator` `scripts/check_timeline.py`) to detect ordering cycles, dangling `T-###` links, and missing knowledge acquisition points.
3. Verify character ages at events, travel time constraints, and separation between chronological order and presentation order in `timeline/EVENT.md`.
4. Never move an event silently; route date or ordering changes through `canon-manager`.
