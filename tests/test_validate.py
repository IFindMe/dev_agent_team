import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("team_validate", ROOT / "scripts" / "validate.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FrontmatterValidationTests(unittest.TestCase):
    def test_all_repository_agents_validate(self):
        self.assertEqual(MODULE.validate(ROOT), [])

    def test_frontmatter_requires_delimiters(self):
        with self.assertRaises(ValueError):
            MODULE.extract_frontmatter("name: missing delimiters")

    def test_permissions_reject_missing_effect(self):
        malformed = 'permissions:\n  - action: "read"\n    resource: "*"'
        with self.assertRaises(ValueError):
            MODULE.parse_rules(malformed)

    def test_read_only_agent_search_requires_approval(self):
        for agent in ("architect", "builder", "designer", "detective", "explorer", "maintainer", "researcher", "reviewer", "tester", "toolsmith", "tracker", "workflow-architect", "writer"):
            content = (ROOT / "agents" / f"{agent}.md").read_text(encoding="utf-8")
            self.assertIn('  - action: "grep"\n    resource: "*"\n    effect: ask', content)
            self.assertNotIn('resource: "git show *"\n    effect: allow', content)

    def test_researcher_web_access_is_approval_gated(self):
        content = (ROOT / "agents" / "researcher.md").read_text(encoding="utf-8")
        rules = MODULE.parse_rules(MODULE.extract_frontmatter(content))
        for action in ("webfetch", "websearch"):
            self.assertTrue(
                any(r["action"] == action and r["effect"] == "ask" for r in rules),
                f"{action} must require approval",
            )
        self.assertFalse(any(r["action"] == "shell" and r["effect"] == "allow" for r in rules))

    def test_orchestrator_reads_only_coordination_artifacts(self):
        content = (ROOT / "agents" / "orchestrator.md").read_text(encoding="utf-8")
        rules = MODULE.parse_rules(MODULE.extract_frontmatter(content))
        reads = {r["resource"] for r in rules if r["action"] == "read" and r["effect"] == "allow"}
        self.assertEqual(reads, {".opencode/reports/**", ".tasks/**"})

    def test_permissions_accept_valid_rules(self):
        valid = 'permissions:\n  - action: "*"\n    resource: "*"\n    effect: deny'
        self.assertEqual(
            MODULE.parse_rules(valid),
            [{"action": "*", "resource": "*", "effect": "deny"}],
        )


if __name__ == "__main__":
    unittest.main()
