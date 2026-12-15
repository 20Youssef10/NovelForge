---
description: Ingest and triage human beta-reader, critique-partner, or editorial feedback
argument-hint: "<feedback-file-or-notes>"
---

Triage external reader or editor feedback without silently rewriting prose or Style DNA.

1. Load `feedback-intake`. Record raw notes verbatim in `quality/EXTERNAL_FEEDBACK.md` with reader source, draft scope, and passage location.
2. Deduplicate against `quality/FINDINGS.md` so known issues link to existing `F-###` IDs.
3. Separate factual/continuity claims from craft/taste suggestions, and verify factual claims against `canon/facts.md`, `timeline/EVENT.md`, and `knowledge/LEDGER.md`.
4. Defend `style/style-dna.md` and `AUTHOR_PROFILE.md` against suggestions that flatten voice toward generic defaults.
5. Present incompatible notes between multiple readers as an explicit author ruling (`PENDING`), never averaged automatically.
6. Route accepted fixes through `canon-manager` and `version-control` according to risk level.
