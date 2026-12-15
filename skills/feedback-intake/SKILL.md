---
name: feedback-intake
description: Ingest, verify, and triage human beta-reader, critique-partner, and editorial feedback against project canon, Style DNA, and existing findings without overwriting voice or triggering silent rewrites. Use when importing external comments or reconciling conflicting reader notes.
---
# External Feedback Intake v2.8

Human readers spot real blind spots, but they also offer conflicting taste advice and propose changes that break downstream promises. Triage feedback before acting on it.

## Principle

Verify facts, preserve voice, and isolate decisions. External notes are inputs to judgement, never commands to rewrite chapters silently.

## Phased intake

1. **Inventory and deduplicate.** Record every note verbatim with reader identifier, draft scope, and passage location in `quality/EXTERNAL_FEEDBACK.md`. Check `quality/FINDINGS.md` so already-known issues are cross-referenced rather than duplicated.
2. **Separate fact from taste.** Classify each note into continuity/factual break, clarity/confusion, pacing/tension, voice, craft suggestion, or praise.
3. **Verify against project files.** Check claimed continuity errors against `canon/facts.md`, `timeline/EVENT.md`, `knowledge/LEDGER.md`, and `obligations/INDEX.md`. A reader forgetting an earlier detail is sometimes a signposting problem, not a canon contradiction.
4. **Guard Style DNA and author intent.** Check suggestions against `style/style-dna.md` and `workspace/AUTHOR_PROFILE.md`. Reject advice that pushes distinctive prose toward generic genre defaults unless the author asks for that shift.
5. **Surface disagreements.** When two readers give incompatible advice on the same scene, record both options and wait for the author's ruling rather than averaging them.

## Risk routing

- Verified mechanical continuity or typo slips follow `LOW`-risk local repair rules.
- Scene trims, restructuring, or clue re-timing sit at `MEDIUM` or `HIGH` depending on downstream obligations.
- Any suggestion that alters canon, character fate, or rules routes through `canon-manager` and requires explicit author approval before execution.

## Coordination

Use `quality-gate` and `critique` to record verified findings in `quality/FINDINGS.md`, `narrative-style` to defend Style DNA, `canon-manager` for canon impact, and `version-control` to snapshot before applying approved revisions.
