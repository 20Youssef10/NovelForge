---
description: Run readiness checks and assemble a clean reading manuscript or beta packet
argument-hint: "[scenes|chapters] [--branch name]"
---

Assemble a clean reading manuscript after verifying publication readiness.

1. Load `manuscript-export` and resolve `WORKSPACE`, `NOVEL`, and `BRANCH` via `workspace-manager`.
2. Run `project_report.py` and `lint_prose.py` (when available) to check open `Critical` findings, incomplete retcon migrations, pending merge proposals, glossary drift, and avoided phrases.
3. Run `export_manuscript.py` (with `--require-clean` for external sharing) to assemble prose in reading order, strip metadata blocks, and scan for leaked `UNRESOLVED` placeholders.
4. Record the build, included files, exclusions, and verdict (`READY`, `READY_WITH_KNOWN_ISSUES`, or `BLOCKED`) in `versions/EXPORT_RECORD.md`.
5. Do not edit source prose during export, and never silently mix unmerged branch files into a `MAIN` build.
