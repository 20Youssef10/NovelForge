---
description: Import an existing manuscript, extracting structure, entities, timeline, and Style DNA
argument-hint: "<path>"
---

Import an existing manuscript.

1. Load the `manuscript-import` skill and follow its phases in order.
2. Read the whole draft before writing anything. Inventory first, and report before touching project files.
3. Obtain approval between phases. Intake is a HIGH-risk structural operation.
4. Record every extraction in `import/EXTRACTION_LOG.md` with its source location.
5. Record a verbatim source excerpt, source-relative file path, and line range for each extraction. When available, run the bundled utility at `<NovelForge-install>/scripts/verify_import.py` with the project root and `--source-root <source-root> --strict` before accepting the evidence log; otherwise verify every quote and range manually and report that limitation.
6. Classify nothing as permanent canon until the author confirms it. Everything discovered starts `UNRESOLVED`.
7. Preserve the author's sentences exactly. Import maps structure; it never rewrites prose.
8. Finish with a `critique` run, because this is when structural problems first become visible.
