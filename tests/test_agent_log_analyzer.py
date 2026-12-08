#!/usr/bin/env python3
"""Tests for agent-log-analyzer (markdown logs + Antigravity transcript.jsonl)."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYZE_PATH = (
    REPO_ROOT / ".agents" / "skills" / "agent-log-analyzer" / "scripts" / "analyze.py"
)
TEMPLATE_ANALYZE_PATH = (
    REPO_ROOT
    / "template"
    / ".agents"
    / "skills"
    / "agent-log-analyzer"
    / "scripts"
    / "analyze.py"
)


def _load_module():
    spec = importlib.util.spec_from_file_location("agent_log_analyze", ANALYZE_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class TestAgentLogAnalyzer(unittest.TestCase):
    def test_template_parity(self):
        self.assertEqual(
            ANALYZE_PATH.read_text(encoding="utf-8"),
            TEMPLATE_ANALYZE_PATH.read_text(encoding="utf-8"),
        )

    def test_analyze_markdown_logs(self):
        mod = _load_module()
        with tempfile.TemporaryDirectory() as tmp:
            log_file = Path(tmp) / "2026-12-08.md"
            log_file.write_text(
                "## Time: 10:00\n"
                "**User Request:** fix build\n"
                "**Trajectory Failure:** rg not found\n",
                encoding="utf-8",
            )
            events = mod.analyze_markdown_logs(tmp)
            self.assertEqual(len(events), 2)
            self.assertEqual(events[0]["type"], "User Request")
            self.assertEqual(events[1]["type"], "Trajectory Failure")

    def test_analyze_transcripts_filters_workspace_and_extracts_failures(self):
        mod = _load_module()
        with tempfile.TemporaryDirectory() as tmp:
            brain = Path(tmp)

            # Matching orbit session
            s1_logs = brain / "aaaa1111-0000-0000-0000-000000000000" / ".system_generated" / "logs"
            s1_logs.mkdir(parents=True)
            lines = [
                {
                    "type": "USER_INPUT",
                    "created_at": "2026-12-08T10:00:00Z",
                    "content": "<USER_REQUEST>\n/specify 668\n</USER_REQUEST>",
                },
                {
                    "type": "PLANNER_RESPONSE",
                    "created_at": "2026-12-08T10:00:05Z",
                    "tool_calls": [
                        {"name": "run_command", "args": {"CommandLine": "git status in d:/Projects/orbit"}}
                    ],
                },
                {
                    "type": "GENERIC",
                    "created_at": "2026-12-08T10:00:06Z",
                    "content": "Command exited with code 1.\nrg : not recognized",
                },
                {
                    "type": "USER_INPUT",
                    "created_at": "2026-12-08T10:01:00Z",
                    "content": "<USER_REQUEST>\nuse git grep instead\n</USER_REQUEST>",
                },
            ]
            (s1_logs / "transcript.jsonl").write_text(
                "\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8"
            )

            # Non-matching other workspace session
            s2_logs = brain / "bbbb2222-0000-0000-0000-000000000000" / ".system_generated" / "logs"
            s2_logs.mkdir(parents=True)
            (s2_logs / "transcript.jsonl").write_text(
                json.dumps(
                    {
                        "type": "USER_INPUT",
                        "created_at": "2026-12-08T11:00:00Z",
                        "content": "<USER_REQUEST>\nhello from other-repo\n</USER_REQUEST>",
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            sessions = mod.analyze_transcripts(str(brain), workspace="orbit", limit=10)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0]["session_id"], "aaaa1111")
            self.assertEqual(sessions[0]["user_msgs"], ["/specify 668", "use git grep instead"])
            self.assertEqual(sessions[0]["tool_total"], 1)
            self.assertEqual(len(sessions[0]["failed_cmds"]), 1)
            self.assertEqual(sessions[0]["failed_cmds"][0][0], 1)


if __name__ == "__main__":
    unittest.main()
