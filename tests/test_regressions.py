from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_project
import impact_preview
import project_report
import verify_import


class ProjectIntegrityTests(unittest.TestCase):
    def test_detects_dangling_graph_endpoint_and_bad_obligation_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "NOVEL_BIBLE.md").write_text("# Test\n", encoding="utf-8")
            (project / "graph").mkdir()
            (project / "graph" / "NODES.md").write_text(
                "| ID | Type | Name |\n| --- | --- | --- |\n| C-001 | CHARACTER | A |\n",
                encoding="utf-8",
            )
            (project / "graph" / "EDGES.md").write_text(
                "| From | Relation | To | Status |\n| --- | --- | --- | --- |\n"
                "| C-001 | KNOWS | C-999 | MAYBE |\n",
                encoding="utf-8",
            )
            (project / "obligations").mkdir()
            (project / "obligations" / "INDEX.md").write_text(
                "| ID | Status |\n| --- | --- |\n| O-001 | DONE |\n",
                encoding="utf-8",
            )

            messages = [finding.message for finding in check_project.check_project(project)]
            self.assertTrue(any("Edge target C-999 has no node" in message for message in messages))
            self.assertTrue(any("Unknown edge status 'MAYBE'" in message for message in messages))
            self.assertTrue(any("Unknown obligation status 'DONE'" in message for message in messages))

    def test_reports_duplicate_obligation_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "NOVEL_BIBLE.md").write_text("# Test\n", encoding="utf-8")
            (project / "obligations").mkdir()
            (project / "obligations" / "INDEX.md").write_text(
                "| ID | Status |\n| --- | --- |\n| O-001 | OPEN |\n| O-001 | FULFILLED |\n",
                encoding="utf-8",
            )
            messages = [finding.message for finding in check_project.check_project(project)]
            self.assertTrue(any("Duplicate obligation ID O-001" in message for message in messages))

    def test_unresolved_approval_setting_is_valid_and_json_output_is_parseable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "NOVEL_BIBLE.md").write_text("# Test\n", encoding="utf-8")
            (project / "PROJECT_SETTINGS.md").write_text(
                "Approval strictness: UNRESOLVED\n", encoding="utf-8"
            )
            self.assertEqual(check_project.check_project(project), [])
            stdout = io.StringIO()
            with mock.patch.object(sys, "argv", ["check_project.py", str(project), "--json"]), contextlib.redirect_stdout(stdout):
                self.assertEqual(check_project.main(), 0)
            self.assertEqual(json.loads(stdout.getvalue()), [])


class ImpactPreviewTests(unittest.TestCase):
    def test_traverses_active_graph_and_cites_referenced_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "NOVEL_BIBLE.md").write_text("# Test\n", encoding="utf-8")
            (project / "graph").mkdir()
            (project / "graph" / "NODES.md").write_text(
                "| ID | Type | Name |\n| --- | --- | --- |\n"
                "| C-001 | CHARACTER | Wenna |\n| C-002 | CHARACTER | Master |\n"
                "| E-001 | EVENT | Bell toll |\n",
                encoding="utf-8",
            )
            (project / "graph" / "EDGES.md").write_text(
                "| From | Relation | To | Status | Branch |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| C-001 | KNOWS | C-002 | ACTIVE | MAIN |\n"
                "| C-002 | CAUSED_BY | E-001 | ACTIVE | MAIN |\n"
                "| C-001 | KNOWS | X-001 | ACTIVE | ALT |\n",
                encoding="utf-8",
            )
            (project / "chapters").mkdir()
            (project / "chapters" / "CHAPTER_PLAN.md").write_text(
                "Wenna remembers C-001 and the bell toll E-001.\n", encoding="utf-8"
            )

            result = impact_preview.preview(project, "C-001", depth=2, branch="MAIN")
            self.assertEqual(
                {entity["id"] for entity in result["related_entities"]},
                {"C-001", "C-002", "E-001"},
            )
            self.assertTrue(any(hit.file == "chapters/CHAPTER_PLAN.md" for hit in (
                impact_preview.FileHit(**item) for item in result["file_hits"]
            )))


class ProjectReportTests(unittest.TestCase):
    def test_reports_register_counts_and_evidence_based_focus(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "NOVEL_BIBLE.md").write_text(
                "Title: Example\nStatus: DRAFTING\nCanon branch: MAIN\n", encoding="utf-8"
            )
            (project / "obligations").mkdir()
            (project / "obligations" / "INDEX.md").write_text(
                "| ID | Expected window | Status |\n| --- | --- | --- |\n"
                "| O-001 | Ch 4 | OPEN |\n| O-002 | Ch 2 | BLOCKED |\n",
                encoding="utf-8",
            )
            (project / "quality").mkdir()
            (project / "quality" / "FINDINGS.md").write_text(
                "## Open\n| ID | Severity | Finding |\n| --- | --- | --- |\n"
                "| F-001 | Critical | Timeline contradicts canon |\n\n"
                "| F-002 | Moderate | An accepted style choice |\n\n"
                "## Accepted risks\n| ID | Finding | Why accepted |\n| --- | --- | --- |\n"
                "| F-002 | An accepted style choice | Author decision |\n\n"
                "## Resolved\n| ID | Finding | Resolution |\n| --- | --- | --- |\n"
                "| F-002 | Closed | Fixed |\n",
                encoding="utf-8",
            )
            (project / "canon").mkdir()
            (project / "canon" / "unresolved.md").write_text(
                "| ID | Question | Status |\n| --- | --- | --- |\n"
                "| U-001 | Who sealed the route? | OPEN |\n",
                encoding="utf-8",
            )
            result = project_report.report(project)
            self.assertEqual(result["obligations"]["open_or_blocked"], 2)
            self.assertEqual(result["findings"]["by_severity"], {"CRITICAL": 1})
            self.assertEqual(result["findings"]["open"], 1)
            self.assertEqual(result["unresolved_canon_questions"]["count"], 1)
            self.assertIn("Critical findings", result["suggested_focus"])


class ImportEvidenceTests(unittest.TestCase):
    def test_verifies_exact_excerpt_within_declared_lines(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            source = root / "source"
            (project / "import").mkdir(parents=True)
            source.mkdir()
            (source / "chapter-01.txt").write_text("The bell rang twice.\nWenna ran.\n", encoding="utf-8")
            (project / "import" / "EXTRACTION_LOG.md").write_text(
                "| ID | Fact | Source file | Source lines | Verbatim evidence |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| I-001 | Bell rang twice | chapter-01.txt | 1 | The bell rang twice. |\n",
                encoding="utf-8",
            )
            errors, warnings, checked = verify_import.verify(project, source)
            self.assertEqual((errors, warnings, checked), ([], [], 1))

    def test_rejects_quote_not_found_and_source_path_escape(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            source = root / "source"
            (project / "import").mkdir(parents=True)
            source.mkdir()
            (source / "chapter.txt").write_text("A true line.\n", encoding="utf-8")
            (project / "import" / "EXTRACTION_LOG.md").write_text(
                "| ID | Fact | Source file | Source lines | Verbatim evidence |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| I-001 | False claim | chapter.txt | 1 | Invented sentence. |\n"
                "| I-002 | Escaping claim | ../outside.txt | 1 | A true line. |\n",
                encoding="utf-8",
            )
            errors, _, checked = verify_import.verify(project, source)
            self.assertEqual(checked, 0)
            self.assertTrue(any("does not occur" in error for error in errors))
            self.assertTrue(any("must stay inside source root" in error for error in errors))

    def test_reports_unfilled_citations_as_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            (project / "import").mkdir(parents=True)
            (project / "import" / "EXTRACTION_LOG.md").write_text(
                "| ID | Fact | Source file | Source lines | Verbatim evidence |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| I-001 | Fact | | | |\n",
                encoding="utf-8",
            )
            errors, warnings, checked = verify_import.verify(project, root)
            self.assertEqual((errors, checked), ([], 0))
            self.assertEqual(len(warnings), 1)

    def test_strict_cli_fails_incomplete_evidence_and_emits_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "import").mkdir()
            (project / "import" / "EXTRACTION_LOG.md").write_text(
                "| ID | Fact | Source file | Source lines | Verbatim evidence |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| | | | | |\n",
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with mock.patch.object(
                sys, "argv", ["verify_import.py", str(project), "--strict", "--json"]
            ), contextlib.redirect_stdout(stdout):
                self.assertEqual(verify_import.main(), 1)
            result = json.loads(stdout.getvalue())
            self.assertEqual(result["checked"], 0)
            self.assertTrue(any("no extraction records" in error for error in result["errors"]))


class SkillRegressionTests(unittest.TestCase):
    def test_required_instruction_contracts_remain_present(self) -> None:
        contracts = json.loads((ROOT / "tests" / "skill_contracts.json").read_text(encoding="utf-8"))
        for contract in contracts:
            with self.subTest(contract=contract["name"]):
                text = (ROOT / contract["file"]).read_text(encoding="utf-8")
                for phrase in contract["required_phrases"]:
                    self.assertIn(phrase, text)


class CatalogRegressionTests(unittest.TestCase):
    def test_check_detects_payload_drift(self) -> None:
        spec = importlib.util.spec_from_file_location("build_catalog", ROOT / "scripts" / "build_catalog.py")
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skills = root / "skills"
            catalog = root / "catalog"
            skill = skills / "sample"
            (skill / "references").mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: sample\n---\n# Sample\n", encoding="utf-8")
            (skill / "references" / "NOTES.md").write_text("original", encoding="utf-8")
            with mock.patch.object(module, "SKILLS", skills), mock.patch.object(module, "CATALOG", catalog):
                module.write(module.build())
                (catalog / "sample" / "references" / "NOTES.md").write_text("stale", encoding="utf-8")
                stderr = io.StringIO()
                with mock.patch.object(sys, "argv", ["build_catalog.py", "--check"]), contextlib.redirect_stderr(stderr):
                    self.assertEqual(module.main(), 1)
                self.assertIn("catalog payload drifted", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
