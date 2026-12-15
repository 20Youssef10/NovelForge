#!/usr/bin/env python3
"""Check drafted prose against glossary, avoided style patterns, and objective stylometry."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from check_project import tables

US_TO_GB = {
    "analyze": "analyse",
    "analyzed": "analysed",
    "analyzing": "analysing",
    "behavior": "behaviour",
    "behaviors": "behaviours",
    "color": "colour",
    "colors": "colours",
    "colored": "coloured",
    "favor": "favour",
    "favors": "favours",
    "favored": "favoured",
    "favorite": "favourite",
    "honor": "honour",
    "honored": "honoured",
    "center": "centre",
    "centered": "centred",
    "defense": "defence",
    "offense": "offence",
    "judgment": "judgement",
    "acknowledgment": "acknowledgement",
    "fulfillment": "fulfilment",
    "traveling": "travelling",
    "traveled": "travelled",
    "canceled": "cancelled",
    "modeling": "modelling",
    "labeled": "labelled",
    "artifact": "artefact",
    "artifacts": "artefacts",
    "realize": "realise",
    "realized": "realised",
    "recognize": "recognise",
    "recognized": "recognised",
    "organize": "organise",
    "organized": "organised",
}

FILTER_VERBS = ("felt", "seemed", "noticed", "appeared", "began to", "started to", "could feel", "could see")
STOPWORDS = {
    "the", "and", "that", "have", "for", "not", "with", "you", "this", "but", "his",
    "from", "they", "she", "her", "him", "was", "were", "are", "had", "has", "been",
    "into", "than", "then", "there", "their", "them", "what", "when", "where", "which",
    "while", "would", "could", "should", "about", "after", "before", "over", "under",
    "only", "still", "just", "more", "some", "such", "very", "like", "your", "out",
}


@dataclass(frozen=True)
class ProseIssue:
    severity: str
    file: str
    line: int
    category: str
    message: str


def _split_list(value: str) -> list[str]:
    if not value or value.strip().upper() in {"UNRESOLVED", "NONE", "N/A", "—", "-"}:
        return []
    return [part.strip().strip("`\"'") for part in re.split(r"[;,]", value) if part.strip()]


def load_glossary_rules(project: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (forbidden_term, canonical_term) pairs and case-sensitive canonical terms."""
    glossary = project / "glossary" / "GLOSSARY.md"
    if not glossary.is_file():
        return [], []
    forbidden: list[tuple[str, str]] = []
    canonical_terms: list[str] = []
    for header, rows in tables(glossary):
        if not header:
            continue
        first_col = header[0]
        err_col = next((i for i, h in enumerate(header) if h in {"Common error", "Never translate as"}), None)
        for _, row in rows:
            canon = row[0].strip() if row else ""
            if canon and first_col in {"Canonical name", "Term / rank", "Term"}:
                canonical_terms.append(canon)
            if err_col is not None and err_col < len(row):
                for bad in _split_list(row[err_col]):
                    if len(bad) >= 2 and bad.lower() != canon.lower():
                        forbidden.append((bad, canon or "(glossary)"))
    return forbidden, canonical_terms


def load_style_rules(project: Path) -> tuple[list[str], str | None, tuple[int, int] | None]:
    """Return avoided phrases, language variant, and optional target chapter word range."""
    avoided: list[str] = []
    dna = project / "style" / "style-dna.md"
    if dna.is_file():
        text = dna.read_text(encoding="utf-8", errors="replace")
        for label in ("Words or constructions the novel avoids", "Images that must not recur"):
            match = re.search(rf"^\s*{re.escape(label)}:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
            if match:
                avoided.extend(_split_list(match.group(1)))

    lang: str | None = None
    word_range: tuple[int, int] | None = None
    settings = project / "PROJECT_SETTINGS.md"
    if settings.is_file():
        stext = settings.read_text(encoding="utf-8", errors="replace")
        lmatch = re.search(r"^\s*Language variant:\s*(.+)$", stext, re.MULTILINE | re.IGNORECASE)
        if lmatch and "UNRESOLVED" not in lmatch.group(1).upper():
            lang = lmatch.group(1).strip()
        wmatch = re.search(
            r"^\s*Target chapter length:\s*([\d,]+)\s*[–—-]\s*([\d,]+)",
            stext,
            re.MULTILINE | re.IGNORECASE,
        )
        if wmatch:
            word_range = (int(wmatch.group(1).replace(",", "")), int(wmatch.group(2).replace(",", "")))
    return avoided, lang, word_range


def prose_metrics(text: str) -> dict:
    """Compute non-prescriptive quantitative prose telemetry."""
    lines = text.splitlines()
    words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ']+", text)
    sentences = [s.strip() for s in re.split(r"[.!?]+(?:\s|$)", text) if len(s.strip()) > 1]
    sent_lengths = [len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ']+", s)) for s in sentences] or [0]
    sorted_lens = sorted(sent_lengths)
    p90_idx = min(len(sorted_lens) - 1, int(0.9 * len(sorted_lens)))
    non_empty = [l for l in lines if l.strip()]
    dialogue_lines = sum(1 for l in non_empty if any(q in l for q in ('"', "“", "”", "‘", "’")))
    lower = text.lower()
    filter_hits = sum(len(re.findall(rf"\b{re.escape(term)}\b", lower)) for term in FILTER_VERBS)
    content_words = [w.lower().strip("'") for w in words if len(w) >= 4 and w.lower() not in STOPWORDS]
    top_repeats = [
        {"word": word, "count": count}
        for word, count in Counter(content_words).most_common(5)
        if count >= 4
    ]
    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "sentence_len_mean": round(statistics.mean(sent_lengths), 1),
        "sentence_len_p90": sorted_lens[p90_idx],
        "dialogue_line_ratio": round(dialogue_lines / len(non_empty), 2) if non_empty else 0.0,
        "filter_verb_hits": filter_hits,
        "top_repeated_words": top_repeats,
    }


def lint(project: Path, targets: list[Path] | None = None) -> dict:
    project = project.resolve()
    if not (project / "NOVEL_BIBLE.md").is_file():
        raise ValueError("project root has no NOVEL_BIBLE.md")

    forbidden_terms, canonical_terms = load_glossary_rules(project)
    avoided_phrases, lang_variant, word_range = load_style_rules(project)
    check_gb = bool(lang_variant and "en-gb" in lang_variant.lower())

    scan_files: list[Path] = []
    if targets:
        for item in targets:
            if item.is_absolute():
                candidate = item
            elif (project / item).exists():
                candidate = project / item
            else:
                candidate = item.resolve()
            if candidate.is_file():
                scan_files.append(candidate)
            elif candidate.is_dir():
                scan_files.extend(sorted(candidate.rglob("*.md")))
    else:
        for sub in ("scenes", "chapters"):
            d = project / sub
            if d.is_dir():
                scan_files.extend(sorted(d.rglob("*.md")))

    issues: list[ProseIssue] = []
    telemetry: list[dict] = []

    us_pattern = re.compile(r"\b(" + "|".join(US_TO_GB) + r")\b", re.IGNORECASE) if check_gb else None

    for path in scan_files:
        rel = path.relative_to(project).as_posix() if path.is_relative_to(project) else path.as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        metrics = prose_metrics(text)
        telemetry.append({"file": rel, **metrics})

        if word_range and rel.startswith("chapters/") and metrics["word_count"] > 0:
            lo, hi = word_range
            wc = metrics["word_count"]
            if wc < lo or wc > hi:
                issues.append(ProseIssue("INFO", rel, 1, "length", f"Word count {wc} is outside target {lo}–{hi}."))

        for line_no, line in enumerate(text.splitlines(), 1):
            for bad, canon in forbidden_terms:
                if re.search(rf"(?<!\w){re.escape(bad)}(?!\w)", line, re.IGNORECASE):
                    issues.append(ProseIssue("WARN", rel, line_no, "glossary", f"Found {bad!r}; canonical term is {canon!r}."))
            for term in canonical_terms:
                if len(term) < 4 or not any(c.isupper() for c in term):
                    continue
                for match in re.finditer(rf"(?<!\w){re.escape(term)}(?!\w)", line, re.IGNORECASE):
                    if match.group(0) != term:
                        issues.append(ProseIssue("WARN", rel, line_no, "casing", f"Term {match.group(0)!r} differs in case from {term!r}."))
            for phrase in avoided_phrases:
                if len(phrase) >= 3 and re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", line, re.IGNORECASE):
                    issues.append(ProseIssue("WARN", rel, line_no, "style-avoid", f"Avoided expression {phrase!r} appears."))
            if us_pattern:
                for match in us_pattern.finditer(line):
                    found = match.group(0)
                    gb = US_TO_GB.get(found.lower())
                    if gb:
                        issues.append(ProseIssue("WARN", rel, line_no, "language", f"en-US spelling {found!r}; project expects en-GB ({gb!r})."))

    return {
        "project": str(project),
        "files_scanned": len(scan_files),
        "issues": [asdict(i) for i in issues],
        "telemetry": telemetry,
        "notes": [
            "Telemetry is an evidence lead for style-drift and generic-writing-detector, never a quality score.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="NovelForge project root")
    parser.add_argument("targets", nargs="*", type=Path, help="optional files or directories to lint")
    parser.add_argument("--strict", action="store_true", help="exit 1 if any WARN issue is found")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    if not args.project.is_dir():
        print(f"error: project directory does not exist: {args.project}", file=sys.stderr)
        return 2
    try:
        result = lint(args.project, args.targets or None)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Scanned {result['files_scanned']} file(s); found {len(result['issues'])} note(s).")
        for issue in result["issues"]:
            print(f"[{issue['severity']}] {issue['file']}:{issue['line']} ({issue['category']}): {issue['message']}")
        for item in result["telemetry"]:
            print(
                f"  {item['file']}: {item['word_count']} words, "
                f"mean sent {item['sentence_len_mean']}w (p90 {item['sentence_len_p90']}w), "
                f"dialogue ratio {item['dialogue_line_ratio']}, filter verbs {item['filter_verb_hits']}"
            )
    warns = sum(1 for item in result["issues"] if item["severity"] == "WARN")
    return 1 if (args.strict and warns) else 0


if __name__ == "__main__":
    raise SystemExit(main())
