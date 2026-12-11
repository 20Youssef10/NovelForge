---
description: Analyse the impact of a proposed canon change before applying it
argument-hint: "<change>"
---

Analyse a canon change before applying it.

1. Load `canon-manager` and read `references/CHANGE_PROCEDURE.md`.
2. Resolve the affected stable ID and active branch. Run the bundled read-only utility as `python3 <NovelForge-install>/scripts/impact_preview.py <project-root> <ID> --branch <branch>`.
3. Treat graph neighbours and exact file hits as evidence leads, not a complete semantic audit. Check each cited record and inspect relevant domains the utility cannot infer.
4. Fill `templates/CHANGE_IMPACT.md` completely before proposing any edit; cite the preview and list unchecked areas explicitly.
5. Classify risk. A change that cannot be reversed cleanly is HIGH regardless of size.
6. Snapshot via `version-control` before applying.
7. Present options with their gains and costs. For HIGH risk, get approval before execution, not after.
8. Record the change, the reason, the approver, and the migration status. A retcon is not complete until migration is COMPLETE.
