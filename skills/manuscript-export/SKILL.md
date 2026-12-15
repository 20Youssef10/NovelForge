---
name: manuscript-export
description: Run pre-flight readiness checks across quality gates, retcon migrations, glossary consistency, and branch isolation before assembling a clean reading manuscript or beta-reader packet. Use when compiling chapters or scenes for human review, editing, or release.
---
# Manuscript Export v2.8

Never hand a beta reader or publisher a file built from unverified branches, half-applied retcons, or raw metadata scaffolds. Compiling a reading copy is a gated verification step.

## Pre-flight checks

Before assembling prose:

1. Resolve `WORKSPACE`, `NOVEL`, and `BRANCH` via `workspace-manager`. Never mix non-`MAIN` branch drafts into a `MAIN` export unless the author explicitly requested a branch build.
2. Run `project_report.py` (when available) to check open `Critical` findings, incomplete retcon migrations in `canon/retcons.md`, and `PENDING` merge proposals in `versions/MERGE_PROPOSAL.md`.
3. Run `lint_prose.py` (when available) against the target prose to surface `glossary/GLOSSARY.md` drift, avoided expressions from `style/style-dna.md`, language-variant slips, and quantitative telemetry anomalies.
4. Run `export_manuscript.py` (when available) to assemble clean reading Markdown in chapter/scene order, strip NovelForge metadata control blocks, and scan for leaked `UNRESOLVED` markers.

## Readiness verdicts

- **READY** — no open `Critical` findings, no `BLOCKED` gate verdicts, no incomplete retcon migrations, and zero `UNRESOLVED` leaks in included prose.
- **READY_WITH_KNOWN_ISSUES** — non-blocking findings or accepted risks remain and are documented for the recipient (requires author confirmation for external sharing).
- **BLOCKED** — `Critical` findings, incomplete retcon migrations, or `UNRESOLVED` text inside prose block export until resolved or explicitly overridden by the author.

## Record

Log every build in `versions/EXPORT_RECORD.md` with target audience, branch, source scope, included files, excluded omissions, and verdict. Never edit source scenes during export; fix source defects separately through `scene-writing` and `version-control`.

## Coordination

Use `quality-gate` to confirm unit readiness, `canon-manager` to verify retcon migration status, `localisation` for glossary integrity, and `version-control` to snapshot the exported state.
