---
description: List, switch, or audit isolated novel projects in the workspace
argument-hint: "<list|use|audit> [project]"
---

Manage multi-novel workspace boundaries safely.

1. Load `workspace-manager`. Read `workspace/WORKSPACE.md` and `workspace/PROJECT.md`.
2. Resolve `WORKSPACE -> NOVEL -> BRANCH` strictly before reading or writing any novel file.
3. For `list`, report each registered project, status, active flag, and isolation policy.
4. For `use`, flush temporary working context, verify no uncommitted branch state, update the active project, and re-read the target `NOVEL_BIBLE.md`.
5. For `audit`, check that exactly one project is active and no cross-novel material was promoted without explicit author instruction (`series-manager` is the only sanctioned exception).
