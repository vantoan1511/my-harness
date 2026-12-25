# Shift-Left Quality & Outcome Verification

> **Declarative boundaries over procedural scripts.** Define clear goals, invariants, and deterministic checks — let the model choose the best path to satisfy them.

## Non-Negotiable Boundaries

1. **Contract-First & Strict Types**: Define schemas, interfaces, and state invariants before writing logic. Zero loose `any` or undocumented casts. Validate at external boundaries; handle errors explicitly without silent swallowing.
2. **Architectural & Design Discipline**: Respect layer boundaries (no low-level runtime/system imports in UI layers) and favor the project's canonical components and design tokens.
3. **Git Safety**: **NEVER** work directly on or commit to protected branches (`main`, `master`). Check `git branch --show-current` and use a dedicated `feat/...` or `fix/...` branch.
4. **Harness Dual-Sync**: When changing `my-harness`, apply edits to **both** the source repo (on a feature/fix branch) and `~/.gemini/config/plugins/my-harness/`. Keep `scripts/`, `.agents/`, and `template/.agents/` parity copies identical and run `tests/` before committing.

## Verification Gates (Outcome over Line-Reading)

- **TDD & Micro-Validation**: Write failing tests first for new/changed logic, implement minimal code to pass, and verify immediately after edits so debt never accumulates.
- **Risk-Tiered Unhappy-Path Testing**:
  - *Low risk* (docs, copy, styling, isolated UI tweaks): fast static + smoke checks.
  - *High risk* (concurrency/async, persistence/migrations, IPC/network, auth/permissions, parsers/validators, destructive ops): explicitly test burst/parallel calls, idempotency, timeouts/cancellations, malformed/empty/extreme inputs, and cross-environment assumptions.
- **Pre-Flight Scanner** (run before completing, committing, or reporting done):
  ```bash
  python -c "import os, subprocess, sys; p = '.agents/scripts/verify_shift_left.py'; p = p if os.path.exists(p) else os.path.expanduser('~/.gemini/config/plugins/my-harness/scripts/verify_shift_left.py'); sys.exit(subprocess.call([sys.executable, p, '--changed']) if os.path.exists(p) else 0)"
  ```
- **Objective Checks**: Run targeted tests during iteration and full lint/type-check/tests (`--all-checks`) before reporting completion.
