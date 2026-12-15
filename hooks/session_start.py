#!/usr/bin/env python3
"""
SessionStart hook for NovelForge.

Runs when a supported agent opens a session and, if the working directory is
part of a NovelForge project, emits a short context block describing where the
novel stands. This is what makes cross-session continuity real rather than
aspirational: the agent learns the project position without being told.

Never fails a session. If anything at all goes wrong it exits 0 silently,
because a broken context hook must never block the author's work.

Hook protocol: expects a JSON event on stdin. Emits plain text on stdout, which
the host injects as session context. Supports the ${PLUGIN_ROOT} convention used
by both Codex and Claude Code.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

MARKER = "NOVEL_BIBLE.md"
MAX_LIST = 8
OPEN_OBLIGATIONS = {"OPEN", "BLOCKED"}


def find_project(start: Path) -> Path | None:
    """Walk upward looking for a project root containing NOVEL_BIBLE.md."""
    for candidate in [start, *start.parents]:
        if (candidate / MARKER).is_file():
            return candidate
    return None


def read_text(path: Path, limit: int | None = None) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        return text if limit is None else text[:limit]
    except OSError:
        return ""


def is_placeholder(value: str | None) -> bool:
    """Reject unfilled template values."""
    if value is None:
        return True
    text = value.strip().strip("`")
    if not text or text.endswith("..."):
        return True
    lowered = text.lower()
    if lowered in {"tbc", "todo", "n/a", "none", "unset", "unresolved", "branch name", "id"}:
        return True
    if " / " in text:
        segments = [s.strip() for s in text.split(" / ")]
        if len(segments) >= 2 and all(len(s) <= 30 for s in segments):
            return True
    if lowered.startswith(("see ", "path:", "id:", "(path")):
        return True
    return False


def read_value(text: str, key: str) -> str | None:
    """Pull a '- Key: value' or 'Key: value' value (joining wrapped lines), ignoring placeholders."""
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        stripped = line.strip().lstrip("-").strip()
        if not stripped.lower().startswith(key.lower() + ":"):
            continue
        parts = [stripped.split(":", 1)[1].strip()]
        for nxt in lines[idx + 1:]:
            ns = nxt.strip()
            if not ns or ns.startswith(("#", "|", "-")) or re.match(r"^[A-Za-z][A-Za-z0-9 /_-]*:", ns):
                break
            parts.append(ns)
        value = " ".join(p for p in parts if p).strip()
        return None if is_placeholder(value) else value.strip("`")
    return None


def split_cells(line: str) -> list[str]:
    """Split a Markdown table row, respecting escaped pipes."""
    content = line.strip()
    if content.startswith("|"):
        content = content[1:]
    if content.endswith("|"):
        content = content[:-1]
    out: list[str] = []
    current: list[str] = []
    escaped = False
    for char in content:
        if char == "|" and not escaped:
            out.append("".join(current).replace(r"\|", "|").strip().strip("`"))
            current = []
        else:
            current.append(char)
        escaped = char == "\\" and not escaped
        if char != "\\":
            escaped = False
    if current:
        out.append("".join(current).replace(r"\|", "|").strip().strip("`"))
    return out


def parse_tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    """Return Markdown tables as (headers, rows)."""
    lines = text.splitlines()
    result: list[tuple[list[str], list[list[str]]]] = []
    index = 0
    while index + 1 < len(lines):
        if "|" not in lines[index] or "|" not in lines[index + 1]:
            index += 1
            continue
        header = split_cells(lines[index])
        separator = split_cells(lines[index + 1])
        if not header or len(header) != len(separator) or not all(
            re.fullmatch(r":?-{3,}:?", c) for c in separator
        ):
            index += 1
            continue
        rows: list[list[str]] = []
        index += 2
        while index < len(lines) and "|" in lines[index]:
            row = split_cells(lines[index])
            if row and any(row):
                rows.append(row)
            index += 1
        result.append((header, rows))
    return result


def section_body(text: str, heading: str) -> str:
    """Return content under a '## <heading>' section up to the next '## '."""
    match = re.search(
        rf"^##\s+{re.escape(heading)}\s*$([\s\S]*?)(?=^##\s|\Z)",
        text,
        re.MULTILINE | re.IGNORECASE,
    )
    return match.group(1) if match else ""


def count_open_obligations(project: Path) -> int:
    """Count unresolved obligations from the canonical index when available."""
    index = project / "obligations" / "INDEX.md"
    if index.is_file():
        text = read_text(index)
        for header, rows in parse_tables(text):
            if "ID" not in header or "Status" not in header:
                continue
            id_col = header.index("ID")
            status_col = header.index("Status")
            count = 0
            found = False
            for row in rows:
                oid = row[id_col].strip() if id_col < len(row) else ""
                if not re.fullmatch(r"O-\d+", oid, re.IGNORECASE):
                    continue
                found = True
                status = (row[status_col].strip().upper() if status_col < len(row) else "")
                if status in OPEN_OBLIGATIONS:
                    count += 1
            if found:
                return count

    obligation = project / "obligations" / "OBLIGATION.md"
    if not obligation.is_file():
        return 0
    text = read_text(obligation)
    if not text:
        return 0

    count = 0
    current_id = False
    current_status = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- ID:"):
            if current_id and current_status in OPEN_OBLIGATIONS:
                count += 1
            current_id = bool(stripped.split(":", 1)[1].strip())
            current_status = ""
        elif stripped.upper().startswith("- STATUS:"):
            current_status = stripped.split(":", 1)[1].strip().upper()
    if current_id and current_status in OPEN_OBLIGATIONS:
        count += 1
    return count


def count_open_critical_findings(project: Path) -> int:
    """Count open Critical findings from quality/FINDINGS.md, excluding accepted risks."""
    findings = project / "quality" / "FINDINGS.md"
    if not findings.is_file():
        return 0
    text = read_text(findings)
    if not text:
        return 0

    accepted_ids: set[str] = set()
    accepted_text = section_body(text, "Accepted risks")
    if accepted_text:
        for header, rows in parse_tables(accepted_text):
            if "ID" not in header:
                continue
            id_col = header.index("ID")
            for row in rows:
                fid = row[id_col].strip().upper() if id_col < len(row) else ""
                if re.fullmatch(r"F-\d+", fid):
                    accepted_ids.add(fid)

    open_text = section_body(text, "Open") or text
    count = 0
    for header, rows in parse_tables(open_text):
        if not {"ID", "Severity", "Finding"}.issubset(header):
            continue
        id_col = header.index("ID")
        sev_col = header.index("Severity")
        finding_col = header.index("Finding")
        for row in rows:
            fid = row[id_col].strip().upper() if id_col < len(row) else ""
            sev = row[sev_col].strip().upper() if sev_col < len(row) else ""
            desc = row[finding_col].strip() if finding_col < len(row) else ""
            if re.fullmatch(r"F-\d+", fid) and desc and sev == "CRITICAL" and fid not in accepted_ids:
                count += 1
        break
    return count


def read_settings_summary(project: Path) -> tuple[str | None, str | None, list[str]]:
    """Read approval strictness, autonomy ceiling, and disabled engines from PROJECT_SETTINGS.md."""
    settings = project / "PROJECT_SETTINGS.md"
    if not settings.is_file():
        return None, None, []
    text = read_text(settings)
    strictness = read_value(text, "Selected") or read_value(text, "Approval strictness")
    if strictness:
        strictness = strictness.split()[0].strip("`")
        if strictness.upper() == "UNRESOLVED":
            strictness = None
    ceiling = read_value(text, "Autonomy ceiling")
    if ceiling and ceiling.lower().startswith("(optional"):
        ceiling = None

    disabled: list[str] = []
    engine_section = section_body(text, "Engine selection")
    for header, rows in parse_tables(engine_section):
        if "Engine" not in header:
            continue
        eng_col = header.index("Engine")
        for row in rows:
            engine = row[eng_col].strip().strip("`") if eng_col < len(row) else ""
            if engine and not is_placeholder(engine):
                disabled.append(engine)
        break
    return strictness, ceiling, disabled[:MAX_LIST]


def count_incomplete_retcons(project: Path) -> int:
    """Count retcon records whose migration status is not COMPLETE."""
    retcons = project / "canon" / "retcons.md"
    if not retcons.is_file():
        return 0
    text = read_text(retcons)
    incomplete = 0
    for header, rows in parse_tables(text):
        if "ID" not in header or "Migration" not in header:
            continue
        id_col = header.index("ID")
        mig_col = header.index("Migration")
        for row in rows:
            rid = row[id_col].strip() if id_col < len(row) else ""
            mig = row[mig_col].strip().upper() if mig_col < len(row) else ""
            if re.fullmatch(r"(?:RC|R)-\d+", rid, re.IGNORECASE) and mig and mig != "COMPLETE":
                incomplete += 1
        break
    if incomplete:
        return incomplete
    inc_section = section_body(text, "Incomplete migrations")
    for header, rows in parse_tables(inc_section):
        if "ID" not in header:
            continue
        id_col = header.index("ID")
        for row in rows:
            rid = row[id_col].strip() if id_col < len(row) else ""
            if re.fullmatch(r"(?:RC|R)-\d+", rid, re.IGNORECASE):
                incomplete += 1
    return incomplete


def count_pending_merges(project: Path) -> int:
    """Count pending merge proposals in versions/."""
    proposal = project / "versions" / "MERGE_PROPOSAL.md"
    if not proposal.is_file():
        return 0
    text = read_text(proposal)
    branch = read_value(text, "Branch")
    approval = read_value(text, "Author approval")
    if branch and approval and "PENDING" in approval.upper():
        return 1
    return 0


def main() -> int:
    try:
        try:
            json.loads(sys.stdin.read() or "{}")
        except (json.JSONDecodeError, ValueError):
            pass

        cwd = Path(os.environ.get("NF_PROJECT_DIR") or os.getcwd()).resolve()
        project = find_project(cwd)
        if project is None:
            return 0

        bible = read_text(project / MARKER, limit=6000)
        if not bible:
            return 0

        title = read_value(bible, "Title") or project.name
        status = read_value(bible, "Status")
        branch = read_value(bible, "Canon branch")
        pov = read_value(bible, "POV model")
        tense = read_value(bible, "Tense")

        obligations = count_open_obligations(project)
        critical_open = count_open_critical_findings(project)
        strictness, ceiling, disabled_engines = read_settings_summary(project)
        incomplete_retcons = count_incomplete_retcons(project)
        pending_merges = count_pending_merges(project)

        lines = [
            "",
            "## NovelForge project detected",
            "",
            f"Project root: `{project}`",
            f"Novel: **{title}**",
        ]
        if status:
            lines.append(f"Status: {status}")
        if branch:
            lines.append(f"Canon branch: {branch}")
        if pov or tense:
            lines.append(f"POV / tense: {pov or 'unstated'} / {tense or 'unstated'}")
        if strictness:
            lines.append(f"Approval strictness: {strictness}")
        if ceiling:
            lines.append(f"Autonomy ceiling: {ceiling}")
        if disabled_engines:
            lines.append(f"Disabled engines: {', '.join(disabled_engines)}")

        series = project / "series" / "BOOK.md"
        if series.is_file():
            order = read_value(read_text(series, limit=2000), "Book order")
            if order:
                lines.append(f"Series volume: {order}")

        if critical_open:
            lines.append(f"Open Critical findings: {critical_open} (see `quality/FINDINGS.md`)")
        if incomplete_retcons:
            lines.append(f"Incomplete retcon migrations: {incomplete_retcons} (see `canon/retcons.md`)")
        if pending_merges:
            lines.append(f"Pending branch merge proposals: {pending_merges} (see `versions/MERGE_PROPOSAL.md`)")

        lines += [
            "",
            f"Open narrative obligations: {obligations} (see `obligations/INDEX.md`)",
            "",
            "Load `novel-orchestrator` before acting, and `context-manager` for any multi-file task. "
            "Resolve WORKSPACE, NOVEL, and BRANCH before reading or writing. Project files are canonical; "
            "memory never overrides them. HIGH-risk changes need author approval before execution.",
            "",
        ]

        sys.stdout.write("\n".join(lines))
        return 0
    except Exception:
        # A context hook must never break a session.
        return 0


if __name__ == "__main__":
    sys.exit(main())
