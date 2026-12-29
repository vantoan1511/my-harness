import unittest
from pathlib import Path

class TestSpecifyHandoffFormat(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent
        self.project_skill = self.repo_root / ".agents" / "skills" / "specify" / "SKILL.md"
        self.template_skill = self.repo_root / "template" / ".agents" / "skills" / "specify" / "SKILL.md"

    def test_specify_skills_exist(self):
        self.assertTrue(self.project_skill.exists(), "Project specify SKILL.md must exist")
        self.assertTrue(self.template_skill.exists(), "Template specify SKILL.md must exist")

    def test_specify_skills_are_identical(self):
        project_content = self.project_skill.read_text(encoding="utf-8")
        template_content = self.template_skill.read_text(encoding="utf-8")
        self.assertEqual(project_content, template_content, "Project and template specify SKILL.md must be byte-for-byte identical")

    def test_specify_handoff_has_markdown_headers_and_bullets(self):
        for path in [self.project_skill, self.template_skill]:
            content = path.read_text(encoding="utf-8")
            self.assertIn("## Specification & Implementation Plan Ready", content, f"{path} must contain ## Specification & Implementation Plan Ready")
            self.assertIn("- **Intent**:", content, f"{path} must contain bulleted - **Intent**:")
            self.assertIn("- **Plan**:", content, f"{path} must contain bulleted - **Plan**:")
            self.assertIn("### Root Cause", content, f"{path} must contain ### Root Cause")
            self.assertIn("### Approach", content, f"{path} must contain ### Approach")
            self.assertIn("#### UI Visualization", content, f"{path} must contain #### UI Visualization")
            self.assertIn("#### Algorithm / Flow", content, f"{path} must contain #### Algorithm / Flow")
            self.assertIn("#### Sample Data by Case", content, f"{path} must contain #### Sample Data by Case")
            self.assertIn("### Risks", content, f"{path} must contain ### Risks")
            self.assertIn("### Blockers", content, f"{path} must contain ### Blockers")
            self.assertIn("> **Recommended Next Step (Clean Context & Low Effort)**:", content, f"{path} must contain Recommended Next Step header")
            self.assertIn("```text\n> /implement @.agents/PRPs/plans/{name}.plan.md\n> ```", content, f"{path} must contain copyable code block for /implement")

    def test_specify_asks_about_auto_create_pr_and_target_branch(self):
        for path in [self.project_skill, self.template_skill]:
            content = path.read_text(encoding="utf-8")
            self.assertIn("git branch --show-current", content)
            self.assertIn("Branch Name", content)
            self.assertIn("Auto-Create PR", content)
            self.assertIn("Seamless Mode", content)
            self.assertIn("Base Branch", content)
            self.assertIn("PR Target Branch", content)
            self.assertIn("Delivery & PR Preferences", content)

    def test_specify_retro_guardrails(self):
        for path in [self.project_skill, self.template_skill]:
            content = path.read_text(encoding="utf-8")
            self.assertIn("Codegraph-First Discovery", content)
            self.assertIn("End-to-End Runtime Consumer Trace", content)
            self.assertIn("Layout & Mutation Stability Check", content)
            self.assertIn("Smart Auto-Default", content)
            self.assertIn("requires at least 2 items", content)
            self.assertIn("Skip creating `.agents/PRPs/prds/{name}.prd.md` by default", content)
            self.assertIn("### End-User Behavior & Lifecycle", content)
            self.assertIn("Visual UI Prototyping & Iterative Refinement", content)
            self.assertIn("UI paradigm pivot", content)
            self.assertIn("explicit UI sign-off", content)
            self.assertIn("batch independent", content)

    def test_plan_template_has_auto_create_pr_and_base_branch_metadata(self):
        proj_tpl = self.repo_root / ".agents" / "skills" / "prp-plan" / "resources" / "plan-template.md"
        tmpl_tpl = self.repo_root / "template" / ".agents" / "skills" / "prp-plan" / "resources" / "plan-template.md"
        self.assertEqual(
            proj_tpl.read_text(encoding="utf-8"),
            tmpl_tpl.read_text(encoding="utf-8"),
            "Project and template plan-template.md must be byte-for-byte identical",
        )
        for tpl in [proj_tpl, tmpl_tpl]:
            content = tpl.read_text(encoding="utf-8")
            self.assertIn("- **Branch Name**:", content)
            self.assertIn("- **Auto-Create PR**:", content)
            self.assertIn("- **Base Branch**:", content)

if __name__ == "__main__":
    unittest.main()
