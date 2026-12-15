---
description: Run a spoiler-isolated blind reader pass up to a chosen chapter cutoff
argument-hint: "<cutoff-chapter> [branch]"
---

Simulate a blind reader who knows nothing beyond the prose written up to the cutoff.

1. Load `blind-reader` and confirm the cutoff chapter and active branch (`MAIN` unless explicitly testing a branch).
2. Assemble *only* reader-visible prose up to the cutoff. Strictly withhold `NOVEL_BIBLE.md`, `canon/`, `mysteries/MYSTERY.md`, `obligations/`, `reader/READER_STATE.md`, `knowledge/LEDGER.md`, and future plans.
3. If running in a session that already loaded canon secrets, launch an isolated subagent pass with only the prose files, or warn plainly that the pass is spoiler-contaminated.
4. Record hypotheses, suspect rankings, apparent stakes, and confusion spots in `reader/BLIND_READ.md`.
5. Only after recording blind observations, compare against `reader/READER_STATE.md` and `mysteries/MYSTERY.md`.
6. Classify gaps (`under-signposted`, `over-telegraphed`, `accidental-spoiler`, `aligned`) and log verified issues to `quality/FINDINGS.md`.
