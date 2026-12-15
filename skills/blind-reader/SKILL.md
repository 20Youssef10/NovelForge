---
name: blind-reader
description: Simulate a spoiler-isolated reader using only drafted prose up to a chosen cutoff chapter, withholding the Novel Bible, author truth, and future plans to detect under-signposted clues, accidental spoilers, and clarity gaps. Use when testing mystery fairness, foreshadowing subtlety, or reader comprehension.
---
# Blind Reader Simulator v2.8

Test what the prose actually communicates to someone who has not read your notes. Auditing a mystery with the solution open in context hides missing links because the model bridges them from `Author truth`.

## Isolation discipline

1. **Enforce a strict information wall.** Feed the blind pass *only* the drafted prose in reading order up to the chosen cutoff chapter or scene. Exclude `NOVEL_BIBLE.md`, `canon/`, `mysteries/MYSTERY.md`, `obligations/`, `reader/READER_STATE.md`, `knowledge/LEDGER.md`, and any plans beyond the cutoff.
2. **Use a clean pass.** If running in the same session where you already loaded canon or secrets, either invoke an isolated subagent with only the prose paths or state plainly that the pass is contaminated and cannot count as a true blind read.
3. **Never prompt for the answer.** Ask what questions feel live, who looks suspicious, what rules appear established, and where the reader had to guess.

## Procedure

1. Select the cutoff point and canon branch (`MAIN` unless testing an experiment).
2. Run the isolated read and capture hypotheses, expected payoffs, confusion spots, and apparent stakes without referencing project files.
3. Unseal `reader/READER_STATE.md`, `mysteries/MYSTERY.md`, and `foreshadowing/FORESHADOW.md` only *after* recording the blind observations.
4. Diff intended reader state against observed blind impressions in `reader/BLIND_READ.md`.
5. Classify every mismatch: under-signposted, over-telegraphed, accidental-spoiler, or aligned.
6. Log actionable defects to `quality/FINDINGS.md` via `critique`; route any structural or clue-planting change through `novel-planner` and `canon-manager`.

## Failure modes

- Confirming that a clue works because *you* recognise its significance from the outline.
- Treating confusion about basic staging or speaker attribution as deliberate literary ambiguity.
- Leaking branch-local scenes into a `MAIN` reader pass.

## Coordination

Use `reader-knowledge` to reconcile the intended information model, `mystery-engine` for fair solvability rules, `foreshadowing` for plant strength, and `critique` to record verified findings.
