---
description: Create or adopt a novel project, initialising the Novel Bible and domain structure
argument-hint: "[title] [genre]"
---

Create or adopt a novel project.

1. Load `project-scaffold` and `novel-orchestrator`, and follow the state machine.
2. If the author names an existing manuscript or a directory, route to `manuscript-import` instead of scaffolding.
3. Otherwise offer the optional `MINIMAL`, `MYSTERY`, `SERIES`, `POWER_FANTASY`, or
   `CUSTOM` starter profile. Confirm its candidate domains with the author; a
   profile is a prompt, never permission to create every listed file.
4. Scaffold from `templates/project/`, creating only the domains the novel
   actually needs, and record configuration in `PROJECT_SETTINGS.md`.
5. Fill `NOVEL_BIBLE.md` with identity, premise, and canon policy. Record POV, tense,
   and approval strictness in `PROJECT_SETTINGS.md`. Leave any undecided field
   `UNRESOLVED` rather than inventing it.
6. Register the project in `workspace/PROJECT.md` so the workspace knows it exists.
7. Report what was created and what was deliberately left empty, and why.
