# Extraction Log

Every fact discovered from the manuscript, with its source. An extraction without a citation becomes a guess that later work will trust.

| ID | Fact | Type | Source (chapter / scene) | Source file | Source lines | Verbatim evidence | Confidence | Canon status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | | |

## Name ambiguities
Characters or places appearing under more than one name. Do not merge without an author decision.

| Apparent entity | Names seen | Locations | Possible readings | Decision |
| --- | --- | --- | --- | --- |
| | | | one person / two people / deliberate reveal | |

## Knowledge states
Who knows what, and when they learned it, as established by the draft rather than assumed.

| Entity | Fact | Acquisition point | How acquired | Confidence in the draft |
| --- | --- | --- | --- | --- |
| | | | observed / told / inferred / assumed | |

## Setups found
Foreshadowing and obligations present in the draft, including ones with no recorded intent.

| ID | Setup | Where planted | Apparent intended payoff | Payoff present? | Status |
| --- | --- | --- | --- | --- | --- |
| | | | | | PLANTED / PAID_OFF / ABANDONED / RETCON_REQUIRED |

Abandoned and forgotten setups are recorded with the reason unknown rather than assumed intentional.

## Evidence verification

Keep the source manuscript unchanged. For every extraction, record a source-relative
file path, a one-based line or line range, and a short verbatim excerpt. The quote
must occur within that exact range. Run the bundled verifier after extraction;
use `--strict` to fail on rows with missing citations:

```bash
python3 <NovelForge-install>/scripts/verify_import.py <project-root> \
  --source-root <manuscript-text-root> --strict
```

Sources must be UTF-8 text files (for example `.txt` or `.md`). Never replace an
unavailable or ambiguous quote with a paraphrase and call it verified.

## Style sample
Passages the author confirms as characteristic, used as the Style DNA baseline.

| Chapter | Passage reference | What it establishes |
| --- | --- | --- |
| | | diction / rhythm / distance / dialogue ratio / imagery |

Author confirmation that this is the voice to preserve:

## Terminology harvested
Invented words copied exactly as written, for `glossary/GLOSSARY.md`:

| Term | Meaning as used | Source | Ambiguity |
| --- | --- | --- | --- |
| | | | |

## Open questions
| # | Question | Why intake could not answer | Who decides |
| --- | --- | --- | --- |
| 1 | | | Author |
