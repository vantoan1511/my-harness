import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import harness

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestGitHubProjectsSkillsAndWorkflow(unittest.TestCase):
    def setUp(self):
        self.repo_root = REPO_ROOT

    def _assert_pair_identical(self, rel_path: Path):
        proj = self.repo_root / ".agents" / rel_path
        tmpl = self.repo_root / "template" / ".agents" / rel_path
        self.assertTrue(proj.exists(), f"Missing .agents/{rel_path.as_posix()}")
        self.assertTrue(tmpl.exists(), f"Missing template/.agents/{rel_path.as_posix()}")
        self.assertEqual(
            proj.read_text(encoding="utf-8"),
            tmpl.read_text(encoding="utf-8"),
            f".agents/{rel_path.as_posix()} and template/.agents/{rel_path.as_posix()} must be identical",
        )
        return proj.read_text(encoding="utf-8")

    def test_schema_includes_github_project(self):
        schema = json.loads((self.repo_root / "harness.schema.json").read_text(encoding="utf-8"))
        self.assertIn("github_project", schema["properties"])

    def test_github_backlog_assets_split_out_of_harness(self):
        self.assertFalse((self.repo_root / "skills").exists(), "Top-level skills/ should not exist")
        for rel in (
            Path(".agents") / "skills" / "github-project-setup",
            Path(".agents") / "skills" / "github-backlog-management",
            Path("template") / ".agents" / "skills" / "github-project-setup",
            Path("template") / ".agents" / "skills" / "github-backlog-management",
            Path("scripts") / "gh_project.py",
            Path(".agents") / "scripts" / "gh_project.py",
            Path("template") / ".agents" / "scripts" / "gh_project.py",
        ):
            self.assertFalse((self.repo_root / rel).exists(), f"{rel.as_posix()} should be moved to github-backlog plugin")

    def test_specify_supports_issue_and_clear_gate(self):
        text = self._assert_pair_identical(Path("skills") / "specify" / "SKILL.md")
        self.assertIn("gh issue view", text)
        self.assertIn("Clear?", text)
        self.assertIn("check-ready", text)
        self.assertIn("plugins/github-backlog/scripts/gh_project.py", text)
        self.assertNotIn("plugins/my-harness/scripts/gh_project.py", text)
        self.assertIn("gh issue edit", text)
        self.assertIn("## Specification & Implementation Plan Ready", text)

    def test_prp_plan_and_template_support_github_issue(self):
        plan_skill = self._assert_pair_identical(Path("skills") / "prp-plan" / "SKILL.md")
        plan_tpl = self._assert_pair_identical(Path("skills") / "prp-plan" / "resources" / "plan-template.md")
        self.assertIn("gh issue view", plan_skill)
        self.assertIn("check-ready", plan_skill)
        self.assertIn("GitHub Issue", plan_tpl)
        self.assertIn("Parent Epic", plan_tpl)

    def test_implement_and_report_template_support_merge_close_and_known_issues(self):
        impl_text = self._assert_pair_identical(Path("skills") / "implement" / "SKILL.md")
        report_tpl = self._assert_pair_identical(Path("skills") / "implement" / "resources" / "report-template.md")

        self.assertIn("In Progress", impl_text)
        self.assertIn("set-status", impl_text)
        self.assertIn("plugins/github-backlog/scripts/gh_project.py", impl_text)
        self.assertNotIn("plugins/my-harness/scripts/gh_project.py", impl_text)
        self.assertIn("## Phase 9 — MERGE, CLOSE ISSUE & FOLLOW-UP TRIAGE", impl_text)
        self.assertIn("gh pr merge", impl_text)
        self.assertIn("gh issue create", impl_text)
        self.assertIn("rollup-epic", impl_text)
        self.assertIn("## Known Issues & Follow-Up Tickets", report_tpl)

    def test_pr_skill_supports_merge_close_and_followup_triage(self):
        pr_text = self._assert_pair_identical(Path("skills") / "pr" / "SKILL.md")
        self.assertIn("Phase 7 — MERGE, CLOSE ISSUE & FOLLOW-UP TRIAGE", pr_text)
        self.assertIn("gh pr merge", pr_text)
        self.assertIn("gh issue create", pr_text)
        self.assertIn("set-status", pr_text)
        self.assertIn("plugins/github-backlog/scripts/gh_project.py", pr_text)
        self.assertNotIn("plugins/my-harness/scripts/gh_project.py", pr_text)

    def test_deduplicate_protects_harness_source_repo(self):
        temp_dir = tempfile.mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(temp_dir, ignore_errors=True))
        fake_root = Path(temp_dir) / "harness_repo"
        harness_agents = fake_root / ".agents"
        (harness_agents / "skills" / "implement").mkdir(parents=True)
        (harness_agents / "skills" / "implement" / "SKILL.md").write_text("impl", encoding="utf-8")
        (harness_agents / "rules").mkdir(parents=True)
        (harness_agents / "rules" / "shift-left-quality.md").write_text("rule", encoding="utf-8")

        fake_global = harness.GlobalInstallationInfo(
            is_installed=True,
            global_skills={"code-review", "specify", "implement"},
            global_rules={"shift-left-quality.md", "review-rules.md"},
        )
        with patch.object(harness, "get_harness_root", return_value=fake_root):
            res = harness.deduplicate_project_scope(harness_agents, fake_global, dry_run=False)
        self.assertEqual(res["removed_skills"], [])
        self.assertEqual(res["removed_rules"], [])
        self.assertTrue((harness_agents / "skills" / "implement" / "SKILL.md").exists())
        self.assertTrue((harness_agents / "rules" / "shift-left-quality.md").exists())

        real_agents = harness.get_harness_root() / ".agents"
        real_res = harness.deduplicate_project_scope(real_agents, fake_global, dry_run=True)
        self.assertEqual(real_res["removed_skills"], [])
        self.assertEqual(real_res["removed_rules"], [])


if __name__ == "__main__":
    unittest.main()
