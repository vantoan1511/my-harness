import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "capture_evidence.py"


def _run_git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


class TestCaptureEvidence(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.temp_dir, ignore_errors=True))
        _run_git(self.temp_dir, "init")
        _run_git(self.temp_dir, "config", "user.email", "test@example.com")
        _run_git(self.temp_dir, "config", "user.name", "Test User")
        (self.temp_dir / "app.txt").write_text("v1\n", encoding="utf-8")
        _run_git(self.temp_dir, "add", "app.txt")
        _run_git(self.temp_dir, "commit", "-m", "init")

    def _run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            cwd=self.temp_dir,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_record_passing_command_writes_json_and_markdown(self):
        res = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "unit-tests",
            "--phase", "validate",
            "--ac", "AC-1,AC-2",
            "--cmd", f"{sys.executable} -c \"print('ok-123')\"",
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        ev_dir = self.temp_dir / ".agents" / "PRPs" / "evidence" / "demo"
        ev_json = ev_dir / "evidence.json"
        ev_md = ev_dir / "evidence.md"
        self.assertTrue(ev_json.is_file())
        self.assertTrue(ev_md.is_file())

        data = json.loads(ev_json.read_text(encoding="utf-8"))
        self.assertEqual(len(data["records"]), 1)
        rec = data["records"][0]
        self.assertTrue(rec["passed"])
        self.assertEqual(rec["exit_code"], 0)
        self.assertEqual(rec["ac"], ["AC-1", "AC-2"])
        self.assertIn("ok-123", rec["stdout_tail"])
        self.assertEqual(rec["git_sha"], _run_git(self.temp_dir, "rev-parse", "HEAD"))

    def test_record_red_phase_requires_failure(self):
        fail_res = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "red-test",
            "--phase", "red",
            "--expect-fail",
            "--ac", "AC-1",
            "--cmd", f"{sys.executable} -c \"import sys; print('AssertionError'); sys.exit(1)\"",
        )
        self.assertEqual(fail_res.returncode, 0, fail_res.stderr + fail_res.stdout)

        # Passing command when --expect-fail is set must fail the RED gate
        pass_res = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "bad-red-test",
            "--phase", "red",
            "--expect-fail",
            "--cmd", f"{sys.executable} -c \"print('unexpectedly passed')\"",
        )
        self.assertNotEqual(pass_res.returncode, 0)

    def test_artifact_hashing_and_tamper_detection(self):
        shot = self.temp_dir / "ui-loaded.png"
        shot.write_bytes(b"fake-png-v1")

        # Missing artifact must fail
        missing = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "ui-missing",
            "--phase", "ui",
            "--artifact", "does-not-exist.png",
            "--cmd", f"{sys.executable} -c \"print('ok')\"",
        )
        self.assertNotEqual(missing.returncode, 0)

        # Existing artifact passes and hashes
        ok = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "ui-shot",
            "--phase", "ui",
            "--ac", "AC-3",
            "--artifact", "ui-loaded.png",
            "--cmd", f"{sys.executable} -c \"print('captured')\"",
        )
        self.assertEqual(ok.returncode, 0, ok.stderr + ok.stdout)

        v_ok = self._run_script("verify", "--plan", "demo", "--allow-dirty")
        self.assertEqual(v_ok.returncode, 0, v_ok.stdout + v_ok.stderr)

        # Tampering with the artifact after recording must fail verify
        shot.write_bytes(b"tampered-png-v2")
        v_bad = self._run_script("verify", "--plan", "demo", "--allow-dirty")
        self.assertNotEqual(v_bad.returncode, 0)
        self.assertIn("hash mismatch", (v_bad.stdout + v_bad.stderr).lower())

    def test_verify_detects_stale_commit_sha_and_missing_requirements(self):
        # Record only validate step (no RED step)
        res = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "validate",
            "--phase", "validate",
            "--ac", "AC-1",
            "--cmd", f"{sys.executable} -c \"print('ok')\"",
        )
        self.assertEqual(res.returncode, 0)

        # Missing RED proof fails --require-red
        v_red = self._run_script("verify", "--plan", "demo", "--require-red", "--allow-dirty")
        self.assertNotEqual(v_red.returncode, 0)

        # Missing AC-2 fails --require-ac
        v_ac = self._run_script("verify", "--plan", "demo", "--require-ac", "AC-1,AC-2", "--allow-dirty")
        self.assertNotEqual(v_ac.returncode, 0)

        # Add RED proof and AC-2 coverage -> passes
        self.assertEqual(
            self._run_script(
                "record",
                "--plan", "demo",
                "--step", "red",
                "--phase", "red",
                "--expect-fail",
                "--ac", "AC-1",
                "--cmd", f"{sys.executable} -c \"import sys; sys.exit(1)\"",
            ).returncode,
            0,
        )
        self.assertEqual(
            self._run_script(
                "record",
                "--plan", "demo",
                "--step", "ac2-test",
                "--phase", "integration",
                "--ac", "AC-2",
                "--cmd", f"{sys.executable} -c \"print('ac2 ok')\"",
            ).returncode,
            0,
        )
        v_pass = self._run_script(
            "verify", "--plan", "demo", "--require-red", "--require-ac", "AC-1,AC-2", "--allow-dirty"
        )
        self.assertEqual(v_pass.returncode, 0, v_pass.stdout + v_pass.stderr)

        # Commit a new change -> non-red evidence is now STALE
        (self.temp_dir / "app.txt").write_text("v2\n", encoding="utf-8")
        _run_git(self.temp_dir, "add", "app.txt")
        _run_git(self.temp_dir, "commit", "-m", "v2")

        v_stale = self._run_script("verify", "--plan", "demo", "--allow-dirty")
        self.assertNotEqual(v_stale.returncode, 0)
        self.assertIn("stale", (v_stale.stdout + v_stale.stderr).lower())

    def test_render_outputs_markdown_matrix(self):
        self._run_script(
            "record",
            "--plan", "demo",
            "--step", "api-trace",
            "--phase", "integration",
            "--ac", "AC-1",
            "--cmd", f"{sys.executable} -c \"print('200 OK')\"",
        )
        rendered = self._run_script("render", "--plan", "demo")
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertIn("AC-1", rendered.stdout)
        self.assertIn("api-trace", rendered.stdout)
        self.assertIn("PASS", rendered.stdout)

    def test_command_timeout_is_recorded_as_failed(self):
        res = self._run_script(
            "record",
            "--plan", "demo",
            "--step", "hang",
            "--phase", "validate",
            "--timeout", "1",
            "--cmd", f"{sys.executable} -c \"import time; time.sleep(5)\"",
        )
        self.assertNotEqual(res.returncode, 0)
        ev_json = self.temp_dir / ".agents" / "PRPs" / "evidence" / "demo" / "evidence.json"
        data = json.loads(ev_json.read_text(encoding="utf-8"))
        self.assertEqual(data["records"][0]["exit_code"], 124)
        self.assertFalse(data["records"][0]["passed"])

    def test_capture_evidence_parity_copies_are_identical(self):
        root_copy = (REPO_ROOT / "scripts" / "capture_evidence.py").read_text(encoding="utf-8")
        agents_copy = (REPO_ROOT / ".agents" / "scripts" / "capture_evidence.py").read_text(encoding="utf-8")
        tmpl_copy = (REPO_ROOT / "template" / ".agents" / "scripts" / "capture_evidence.py").read_text(encoding="utf-8")
        self.assertEqual(root_copy, agents_copy)
        self.assertEqual(root_copy, tmpl_copy)

    def test_skills_include_four_evidence_gates(self):
        specify = (REPO_ROOT / ".agents" / "skills" / "specify" / "SKILL.md").read_text(encoding="utf-8")
        implement = (REPO_ROOT / ".agents" / "skills" / "implement" / "SKILL.md").read_text(encoding="utf-8")
        pr_skill = (REPO_ROOT / ".agents" / "skills" / "pr" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Verification Contract", specify)
        self.assertIn("[AUTO-TEST]", specify)
        self.assertIn("[VISUAL]", specify)
        self.assertIn("capture_evidence.py", implement)
        self.assertIn("--test-gate", implement)
        self.assertIn("No Artifact, No Pass", implement)
        self.assertIn("AC-to-Evidence Matrix", pr_skill)
        self.assertIn("Unverified / Human Check Required", pr_skill)


if __name__ == "__main__":
    unittest.main()
