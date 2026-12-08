#!/usr/bin/env python3
"""Analyze agent logs (.agents/logs/*.md) and Antigravity transcript.jsonl files."""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)
EXIT_CODE_RE = re.compile(r"Command exited with code (\d+)")


def analyze_markdown_logs(log_dir: str) -> list[dict[str, str | None]]:
    if not os.path.exists(log_dir):
        print(f"Log directory {log_dir} does not exist.")
        return []

    log_files = sorted(glob.glob(os.path.join(log_dir, "*.md")))
    if not log_files:
        print(f"No markdown log files found in {log_dir}.")
        return []

    print(f"Found {len(log_files)} markdown log files in {log_dir}. Extracting events...\n")
    all_requests: list[dict[str, str | None]] = []

    for log_file in log_files:
        try:
            with open(log_file, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except OSError:
            continue

        current_time: str | None = None
        for line in lines:
            if line.startswith("## Time:"):
                current_time = line.strip().replace("## Time: ", "")
            elif line.startswith("**User Request:**"):
                request = line.strip().replace("**User Request:** ", "")
                all_requests.append(
                    {
                        "file": os.path.basename(log_file),
                        "time": current_time,
                        "type": "User Request",
                        "text": request,
                    }
                )
            elif line.startswith("**Trajectory Failure:**"):
                failure = line.strip().replace("**Trajectory Failure:** ", "")
                all_requests.append(
                    {
                        "file": os.path.basename(log_file),
                        "time": current_time,
                        "type": "Trajectory Failure",
                        "text": failure,
                    }
                )

    if not all_requests:
        print("No user requests found in markdown logs.")
        return []

    print("--- Extracted User Requests & Trajectory Failures ---")
    for req in all_requests:
        print(f"[{req['file']} {req['time']}] [{req['type']}] {req['text']}")

    print("\n--- Markdown Log Summary ---")
    print(f"Total extracted events: {len(all_requests)}")
    return all_requests


def _parse_transcript(transcript_path: Path, workspace_filter: str | None) -> dict | None:
    user_msgs: list[str] = []
    tool_counts: Counter[str] = Counter()
    failed_cmds: list[tuple[int, str]] = []
    first_ts: str | None = None
    workspace_matched = workspace_filter is None
    ws_needle = workspace_filter.lower() if workspace_filter else None

    try:
        with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                if ws_needle and not workspace_matched and ws_needle in line.lower():
                    workspace_matched = True
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if not first_ts and obj.get("created_at"):
                    first_ts = str(obj["created_at"])

                typ = obj.get("type")
                content = str(obj.get("content") or "")
                if typ == "USER_INPUT":
                    m = USER_REQ_RE.search(content)
                    req = (m.group(1) if m else content).strip().replace("\n", " ")
                    if req:
                        user_msgs.append(req)
                elif typ == "PLANNER_RESPONSE":
                    for tc in obj.get("tool_calls") or []:
                        name = str(tc.get("name") or "")
                        if name:
                            tool_counts[name] += 1
                elif typ == "GENERIC":
                    m = EXIT_CODE_RE.search(content)
                    if m:
                        code = int(m.group(1))
                        if code != 0:
                            err_lines = [
                                ln.strip()
                                for ln in content.splitlines()
                                if ln.strip()
                                and not ln.strip().startswith(("Created At:", "Completed At:", "Command exited with code", "Command output:"))
                            ]
                            snippet = " | ".join(err_lines)[:160]
                            failed_cmds.append((code, snippet))
    except OSError:
        return None

    if not workspace_matched:
        return None

    return {
        "session_id": transcript_path.parents[2].name[:8],
        "date": (first_ts or "")[:16],
        "user_msgs": user_msgs,
        "tool_total": sum(tool_counts.values()),
        "failed_cmds": failed_cmds,
    }


def analyze_transcripts(
    brain_dir: str,
    workspace: str | None = None,
    limit: int = 20,
) -> list[dict]:
    root = Path(brain_dir)
    if not root.exists():
        print(f"Antigravity brain directory {brain_dir} does not exist.")
        return []

    candidates: list[Path] = []
    for entry in root.iterdir():
        if not entry.is_dir() or entry.name == "tempmediaStorage":
            continue
        tpath = entry / ".system_generated" / "logs" / "transcript.jsonl"
        if tpath.is_file():
            candidates.append(tpath)

    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    sessions: list[dict] = []
    for tpath in candidates:
        if len(sessions) >= limit:
            break
        parsed = _parse_transcript(tpath, workspace)
        if parsed is not None:
            sessions.append(parsed)

    if not sessions:
        print(f"No matching Antigravity transcripts found in {brain_dir}.")
        return []

    print(f"\n--- Antigravity Transcripts ({len(sessions)} recent sessions) ---")
    total_failures = 0
    multi_turn = 0
    for idx, s in enumerate(sessions, 1):
        turns = len(s["user_msgs"])
        if turns > 1:
            multi_turn += 1
        fails = len(s["failed_cmds"])
        total_failures += fails
        first = s["user_msgs"][0][:100] if s["user_msgs"] else "(subagent/empty)"
        print(
            f"{idx:2d}. [{s['session_id']}] {s['date']} | turns={turns} "
            f"| tools={s['tool_total']} | cmd_fails={fails} | {first}"
        )
        for t_idx, followup in enumerate(s["user_msgs"][1:], 2):
            print(f"      follow-up #{t_idx}: {followup[:120]}")
        for code, snippet in s["failed_cmds"][:2]:
            print(f"      ERR({code}): {snippet[:140]}")

    print("\n--- Transcript Summary ---")
    print(
        f"Sessions scanned: {len(sessions)} | Multi-turn sessions: {multi_turn} "
        f"| Failed commands: {total_failures}"
    )
    return sessions


def analyze_logs(log_dir: str) -> list[dict[str, str | None]]:
    """Backward-compatible helper for analyzing markdown logs directly."""
    return analyze_markdown_logs(log_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze .agents/logs/*.md and Antigravity transcript.jsonl sessions."
    )
    parser.add_argument(
        "positional_log_dir",
        nargs="?",
        default=None,
        help="Optional positional log directory (legacy compatibility).",
    )
    parser.add_argument(
        "--source",
        choices=["auto", "logs", "transcripts"],
        default="auto",
        help="Source to analyze: auto (markdown logs + transcripts), logs, or transcripts.",
    )
    parser.add_argument(
        "--log-dir",
        default=".agents/logs",
        help="Directory containing markdown agent logs (default: .agents/logs).",
    )
    parser.add_argument(
        "--brain-dir",
        default=os.path.join(os.path.expanduser("~"), ".gemini", "antigravity", "brain"),
        help="Antigravity brain directory containing conversation transcripts.",
    )
    parser.add_argument(
        "--workspace",
        default=None,
        help="Optional workspace name/path substring filter for transcripts.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum number of recent transcripts to analyze (default: 20).",
    )
    args = parser.parse_args(argv)

    log_dir = args.positional_log_dir or args.log_dir

    if args.source in ("auto", "logs"):
        analyze_markdown_logs(log_dir)

    if args.source == "transcripts" or (
        args.source == "auto" and os.path.exists(args.brain_dir)
    ):
        analyze_transcripts(args.brain_dir, workspace=args.workspace, limit=args.limit)

    print(
        "\nAgent: Identify repeated corrections, command failures, and friction. "
        "Update .agents/rules/ or GEMINI.md/AGENTS.md for recurring rules, and add "
        "scripts in .agents/scripts/ for deterministic multi-step tasks."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
