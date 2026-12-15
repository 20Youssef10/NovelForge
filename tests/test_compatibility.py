from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class HostCompatibilitySmokeTests(unittest.TestCase):
    def test_openai_and_codex_plugin_references_resolve(self) -> None:
        root = load_json("plugin.json")
        self.assertEqual(root["name"], "novelforge")
        root_extension = root["extensions"]["com.openai"]
        for key in ("logo", "composerIcon"):
            self.assertTrue((ROOT / root_extension["interface"][key][2:]).is_file())
        self.assertTrue((ROOT / root_extension["onboardingSkill"][2:]).is_file())

        codex = load_json(".codex-plugin/plugin.json")
        self.assertEqual(codex["name"], "novelforge")
        self.assertEqual(codex["skills"], "./skills")
        for key in ("logo", "composerIcon"):
            self.assertTrue((ROOT / codex["interface"][key][2:]).is_file())
        onboarding = codex["extensions"]["com.openai"]["onboardingSkill"]
        self.assertTrue((ROOT / onboarding[2:]).is_file())

    def test_claude_and_copilot_manifests_resolve(self) -> None:
        claude = load_json(".claude-plugin/plugin.json")
        hooks_path = ROOT / claude["hooks"][2:]
        hooks = load_json(claude["hooks"][2:])
        self.assertTrue(hooks_path.is_file())
        self.assertIn("SessionStart", hooks["hooks"])

        copilot = load_json(".github/plugin.json")
        self.assertEqual(copilot["name"], "novelforge")
        self.assertTrue(copilot["version"])

    def test_opencode_and_gemini_discovery_links_resolve_to_skills(self) -> None:
        for relative in (".opencode/skills", ".gemini/skills"):
            with self.subTest(path=relative):
                link = ROOT / relative
                self.assertTrue(link.is_dir())
                self.assertTrue((link / "novel-orchestrator" / "SKILL.md").is_file())

    def test_commands_and_session_hook_are_discoverable(self) -> None:
        commands = sorted((ROOT / "commands").glob("*.md"))
        self.assertEqual(len(commands), 30)
        for expected in ("novel-check.md", "blind-read.md", "feedback.md", "export.md", "dashboard.md", "timeline.md"):
            self.assertTrue((ROOT / "commands" / expected).is_file())
        for command in commands:
            self.assertIn("description:", command.read_text(encoding="utf-8"))
        event = load_json("hooks/hooks.json")
        self.assertTrue(event["hooks"]["SessionStart"])
        self.assertTrue((ROOT / "hooks" / "session_start.py").is_file())

    def test_bundled_scripts_ship_inside_orchestrator_skill(self) -> None:
        scripts_dir = ROOT / "skills" / "novel-orchestrator" / "scripts"
        for name in (
            "check_project.py",
            "project_report.py",
            "impact_preview.py",
            "verify_import.py",
            "measure_packet.py",
            "lint_prose.py",
            "check_timeline.py",
            "export_manuscript.py",
            "export_dashboard.py",
            "scaffold_helper.py",
        ):
            self.assertTrue((scripts_dir / name).is_file())


if __name__ == "__main__":
    unittest.main()
