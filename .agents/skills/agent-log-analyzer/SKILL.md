---
name: agent-log-analyzer
description: Analyze agent session logs under .agents/logs/*.md and Antigravity conversation transcripts (transcript.jsonl). Extract repeated user requests, follow-up corrections, command failures, and propose workspace rules or scripts.
---

# Agent Log Analyzer

Analyze agent interactions, user corrections, and command failures from `.agents/logs/*.md` and/or Antigravity native transcripts (`~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl`).

## Steps

1. Run the analysis script (supports both local project and global plugin paths; defaults to `--source auto`, which inspects `.agents/logs` and falls back to or supplements with recent Antigravity transcripts):
   ```bash
   python -c "import os, sys, subprocess; cand = next((p for p in ['.agents/skills/agent-log-analyzer/scripts/analyze.py', os.path.expanduser('~/.gemini/config/plugins/my-harness/skills/agent-log-analyzer/scripts/analyze.py'), os.path.expanduser('~/.agents/skills/agent-log-analyzer/scripts/analyze.py')] if os.path.exists(p)), None); sys.exit(subprocess.run([sys.executable, cand] + sys.argv[1:]).returncode if cand else 1)" --workspace <repo-name> --limit 20
   ```
   Optional flags:
   - `--source auto|logs|transcripts` (default: `auto`)
   - `--workspace <substring>` (filter transcripts mentioning a workspace path/name)
   - `--limit <N>` (max recent transcripts to scan, default: `20`)
   - `--log-dir <path>` (default: `.agents/logs`)
   - `--brain-dir <path>` (default: `~/.gemini/antigravity/brain`)
2. Review extracted user requests, multi-turn corrections, and recurring command failures.
3. If repeated corrections or rules are found:
   - Propose or update rules in `.agents/rules/` or project `GEMINI.md` / `AGENTS.md`.
4. If repeated deterministic tasks or failure-prone CLI steps are identified:
   - Propose automation scripts in `.agents/scripts/` or skill updates in `my-harness`.
