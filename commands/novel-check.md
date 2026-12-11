---
description: Run a read-only structural integrity check on the active NovelForge project
argument-hint: "[project-root]"
---

Check a NovelForge project for structural errors without modifying it.

1. Resolve the active project and branch through `workspace-manager`.
2. Run the bundled utility as `python3 <NovelForge-install>/scripts/check_project.py <project-root>` when the host exposes the plugin installation path. Otherwise apply the same checks from this command and state that the executable checker was unavailable.
3. Report every error and warning with its file and line. Do not repair automatically.
4. The checker validates the Novel Bible marker, graph edge endpoints and statuses, duplicate graph IDs, obligation IDs and statuses, and approval-strictness settings.
5. Explain that absent domains are not errors. If the checker cannot verify a register because it is missing, report that limitation rather than inventing project structure.
