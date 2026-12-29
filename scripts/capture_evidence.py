#!/usr/bin/env python3
"""Machine-generated, SHA-bound verification evidence recorder and gate."""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_OUT_DIR = Path(".agents") / "PRPs" / "evidence"
MAX_OUTPUT_CHARS = 4000


def _git_info(cwd: Path) -> tuple[str, bool]:
    sha_proc = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True, check=False
    )
    sha = sha_proc.stdout.strip() if sha_proc.returncode == 0 else ""
    st_proc = subprocess.run(
        ["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True, check=False
    )
    dirty = bool(st_proc.stdout.strip()) if st_proc.returncode == 0 else False
    return sha, dirty


def _hash_artifact(rel_or_abs: str, cwd: Path) -> dict:
    path = Path(rel_or_abs)
    resolved = path if path.is_absolute() else (cwd / path)
    if not resolved.is_file():
        raise FileNotFoundError(f"Declared artifact does not exist: {rel_or_abs}")
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
    return {"path": rel_or_abs, "sha256": digest, "bytes": resolved.stat().st_size}


def _parse_csv(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def _tail(text: str) -> str:
    stripped = text.strip()
    if len(stripped) <= MAX_OUTPUT_CHARS:
        return stripped
    return "...(truncated)...\n" + stripped[-MAX_OUTPUT_CHARS:]


def _load_bundle(bundle_path: Path) -> dict:
    if not bundle_path.is_file():
        return {"plan": bundle_path.parent.name, "records": []}
    return json.loads(bundle_path.read_text(encoding="utf-8"))


def _render_markdown(bundle: dict) -> str:
    lines = [
        f"# Verification Evidence: {bundle.get('plan', 'unknown')}",
        "",
        "| Step | Phase | AC | Status | Exit | SHA | Artifacts |",
        "|---|---|---|---|---|---|---|",
    ]
    for rec in bundle.get("records", []):
        status = "PASS" if rec.get("passed") else "FAIL"
        acs = ", ".join(rec.get("ac", [])) or "-"
        sha = (rec.get("git_sha") or "-")[:8]
        arts = ", ".join(a["path"] for a in rec.get("artifacts", [])) or "-"
        lines.append(
            f"| `{rec['step']}` | `{rec['phase']}` | {acs} | **{status}** | `{rec['exit_code']}` | `{sha}` | {arts} |"
        )
    lines.append("")
    for rec in bundle.get("records", []):
        lines.append(f"## Step: `{rec['step']}` ({rec['phase']})")
        lines.append(f"- **Command**: `{rec['command']}`")
        lines.append(f"- **Result**: `{'PASS' if rec['passed'] else 'FAIL'}` (exit `{rec['exit_code']}`, {rec['duration_ms']} ms)")
        lines.append(f"- **Commit SHA**: `{rec.get('git_sha') or 'N/A'}` (dirty: `{rec.get('dirty')}`)")
        if rec.get("stdout_tail"):
            lines.extend(["```text", rec["stdout_tail"], "```"])
        if rec.get("stderr_tail"):
            lines.extend(["```text", rec["stderr_tail"], "```"])
        lines.append("")
    return "\n".join(lines)


def _execute_command(cmd: str, cwd: Path, timeout: int) -> tuple[int, str, str, int]:
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, shell=True, capture_output=True, text=True, timeout=timeout, check=False
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return proc.returncode, proc.stdout, proc.stderr, elapsed_ms
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        out = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, out, f"{err}\n[TIMEOUT] Command exceeded {timeout}s".strip(), elapsed_ms


def _save_bundle(plan_dir: Path, bundle: dict) -> None:
    plan_dir.mkdir(parents=True, exist_ok=True)
    (plan_dir / "evidence.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    (plan_dir / "evidence.md").write_text(_render_markdown(bundle), encoding="utf-8")


def cmd_record(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    plan_dir = Path(args.out_dir) / args.plan
    code, stdout, stderr, elapsed_ms = _execute_command(args.cmd, cwd, args.timeout)
    passed = (code != 0) if args.expect_fail else (code == 0)

    try:
        artifacts = [_hash_artifact(a, cwd) for a in (args.artifact or [])]
    except FileNotFoundError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    git_sha, dirty = _git_info(cwd)
    record = {
        "step": args.step,
        "phase": args.phase,
        "ac": _parse_csv(args.ac),
        "command": args.cmd,
        "exit_code": code,
        "expect_fail": bool(args.expect_fail),
        "passed": passed,
        "duration_ms": elapsed_ms,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": git_sha,
        "dirty": dirty,
        "stdout_tail": _tail(stdout),
        "stderr_tail": _tail(stderr),
        "artifacts": artifacts,
    }

    bundle = _load_bundle(plan_dir / "evidence.json")
    bundle["plan"] = args.plan
    records = [r for r in bundle.get("records", []) if r.get("step") != args.step]
    records.append(record)
    bundle["records"] = records
    _save_bundle(plan_dir, bundle)

    tag = "PASS" if passed else "FAIL"
    print(f"[{tag}] Recorded step '{args.step}' (phase={args.phase}, exit={code}, sha={git_sha[:8] or 'none'})")
    return 0 if passed else 1


def _validate_records(records: list[dict], cwd: Path, head_sha: str) -> list[str]:
    errors: list[str] = []
    for rec in records:
        step = rec.get("step", "unknown")
        if not rec.get("passed"):
            errors.append(f"Step '{step}' failed (exit={rec.get('exit_code')}).")
        if rec.get("phase") != "red" and head_sha and rec.get("git_sha") != head_sha:
            errors.append(
                f"Step '{step}' is STALE: recorded at {str(rec.get('git_sha'))[:8]}, HEAD is {head_sha[:8]}."
            )
        for art in rec.get("artifacts", []):
            art_path = Path(art["path"])
            resolved = art_path if art_path.is_absolute() else (cwd / art_path)
            if not resolved.is_file():
                errors.append(f"Artifact missing for step '{step}': {art['path']}")
            elif hashlib.sha256(resolved.read_bytes()).hexdigest() != art["sha256"]:
                errors.append(f"Artifact hash mismatch for step '{step}': {art['path']}")
    return errors


def cmd_verify(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    ev_path = Path(args.out_dir) / args.plan / "evidence.json"
    if not ev_path.is_file():
        print(f"[FAIL] Evidence file not found: {ev_path}", file=sys.stderr)
        return 1

    try:
        bundle = json.loads(ev_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[FAIL] Invalid JSON in {ev_path}: {exc}", file=sys.stderr)
        return 1

    records = bundle.get("records", [])
    if not records:
        print(f"[FAIL] No evidence records found in {ev_path}", file=sys.stderr)
        return 1

    head_sha, dirty = _git_info(cwd)
    errors = _validate_records(records, cwd, head_sha)
    if dirty and not args.allow_dirty:
        errors.append("Working tree is dirty; commit or pass --allow-dirty.")
    if args.require_red and not any(r.get("phase") == "red" and r.get("expect_fail") and r.get("passed") for r in records):
        errors.append("Missing passing RED-phase proof (--phase red --expect-fail).")

    covered_acs = {ac for r in records if r.get("phase") != "red" and r.get("passed") for ac in r.get("ac", [])}
    for req_ac in _parse_csv(args.require_ac):
        if req_ac not in covered_acs:
            errors.append(f"Required AC has no passing non-RED evidence: {req_ac}")

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    print(f"[PASS] Verified {len(records)} evidence record(s) for plan '{args.plan}' at {head_sha[:8] or 'no-git'}.")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    ev_path = Path(args.out_dir) / args.plan / "evidence.json"
    if not ev_path.is_file():
        print(f"[FAIL] Evidence file not found: {ev_path}", file=sys.stderr)
        return 1
    bundle = json.loads(ev_path.read_text(encoding="utf-8"))
    print(_render_markdown(bundle))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Capture and verify SHA-bound execution evidence.")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    rec = sub.add_parser("record", help="Run a command and record its verifiable evidence.")
    rec.add_argument("--plan", required=True)
    rec.add_argument("--step", required=True)
    rec.add_argument("--cmd", required=True)
    rec.add_argument("--phase", default="validate", choices=["red", "green", "validate", "ui", "integration"])
    rec.add_argument("--expect-fail", action="store_true")
    rec.add_argument("--ac", default="")
    rec.add_argument("--artifact", action="append", default=[])
    rec.add_argument("--timeout", type=int, default=300)
    rec.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    rec.set_defaults(func=cmd_record)

    ver = sub.add_parser("verify", help="Verify recorded evidence integrity, freshness, and coverage.")
    ver.add_argument("--plan", required=True)
    ver.add_argument("--require-red", action="store_true")
    ver.add_argument("--require-ac", default="")
    ver.add_argument("--allow-dirty", action="store_true")
    ver.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ver.set_defaults(func=cmd_verify)

    ren = sub.add_parser("render", help="Render recorded evidence as Markdown.")
    ren.add_argument("--plan", required=True)
    ren.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ren.set_defaults(func=cmd_render)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
