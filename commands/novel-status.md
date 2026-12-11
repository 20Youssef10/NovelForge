---
description: Report project health: position, open obligations, unresolved canon, and pending approvals
argument-hint: ""
---

Report project health.

1. Load `context-manager` and resolve WORKSPACE, NOVEL, and BRANCH.
2. When available, run `python3 <NovelForge-install>/scripts/project_report.py <project-root>` for measured counts and cited register rows.
3. Report current narrative position, project status, open obligations and their windows, unresolved canon questions, active mysteries, open findings by severity, pending approvals, and branch state. Verify pending approvals and active mysteries in their project records; the utility does not infer them.
4. Flag blockers such as overdue payoff windows, incomplete retcon migrations, critical findings, or project-integrity errors.
5. End with one useful next action and its evidence. Never treat the utility's suggested focus as an author decision.
6. Do not modify anything. This command reports.
