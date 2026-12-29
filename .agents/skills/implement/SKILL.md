---
name: implement
description: Execute an implementation plan with rigorous validation loops, then automatically commit and create a GitHub PR
---

# PRP Implement

Execute a plan file step-by-step with continuous validation, then seamlessly commit and open a GitHub PR. **Golden Rule**: if any validation fails, fix it immediately — never accumulate broken state or commit/PR with failing checks. *(Optional templates & lookup tables: [`resources/templates-and-reference.md`](./resources/templates-and-reference.md).)*

---

## Phase 0–1 — DETECT & LOAD

1. **Detect tooling** from lockfile/manifest (`Cargo.toml`, `package.json`, `pyproject.toml`, `go.mod`) and note type-check, lint, test, and build commands.
2. **Parse `$ARGUMENTS`** for `<plan-path>` and optional flags:
   - **Standard PR Mode** *(default or `Auto-Create PR: true`)*: validate, commit, push, and create/update PR (Phase 7).
   - **Spike / Local-Only Mode** (`--no-pr`, `--local`, `--spike`, or plan metadata `Auto-Create PR: false` / `auto_create_pr: false` / `spike: true` / `local: true`): validate and commit locally in Phase 6, **skip Phase 7 & Phase 9**, and output:
     `[Spike Completed] Local changes verified and committed locally on branch <branch>. No remote PR was created.`
   - **Uncommitted Local Mode** (`--no-commit` with Spike/Local): keep changes uncommitted/staged in Phase 6 and skip Phase 7 & Phase 9.
   - Optional `--base <branch>` overrides base branch resolution; `--test-gate` pauses after Phase 3 RED tests for user review before writing production code.
3. **Read the plan** and extract: Metadata (`Branch Name` / `branch_name`, `Base Branch` / `base_branch`, `GitHub Issue`, `Parent Epic`, `Auto-Create PR`), Summary, Patterns/MIRROR, Files to Change, Step-by-Step Tasks, Validation Commands, and Acceptance Criteria. Stop with an error if the plan is missing/invalid.

---

## Phase 2 — PREPARE

1. Check `git branch --show-current` and `git status --porcelain`. If on `main`/`master` (or switching is needed) with a dirty working tree, **STOP** and ask the user to stash/commit.
2. **Resolve `<base-branch>`**: `--base` flag → plan `Base Branch`/`base_branch` → `git config --get branch.<current>.base` → closest ancestor remote integration branch (`origin/feat/*`) → `main`.
3. **Resolve `<target-branch>`**: plan `Branch Name`/`branch_name` (if not `"N/A"`) → current non-protected feature branch (`≠ <base-branch>`) → `feat/issue-<number>-{plan-name}` (or `feat/{plan-name}`).
4. **Checkout/create `<target-branch>`**: if creating and linked to `GitHub Issue #<number>` with remote `origin/<base-branch>`, run `gh issue develop <number> --base <base-branch> --name <target-branch> --checkout` (fallback: `git checkout -b <target-branch> <base-branch>`), then `git config branch.<target-branch>.base <base-branch>`.
5. **Transition Project status** (if `GitHub Issue #<number>` is linked): run `gh_project.py set-status <ISSUE_NUMBER> "In Progress"` (checking `.agents/scripts/gh_project.py` then `~/.gemini/config/plugins/my-harness/scripts/gh_project.py`).
6. Sync remote if tracking exists (`git pull --rebase origin HEAD`).

---

## Phase 3 — EXECUTE

For each task in **Step-by-Step Tasks**:
1. **Read MIRROR / target symbols first** before writing tests or code (avoid guessing helper names or enum variants).
2. **TDD (RED → GREEN) with RED-Proof**: write failing tests from `TEST_FIRST`, record the real failure via `capture_evidence.py record --plan <name> --step <task>-red --phase red --expect-fail --ac <ACs> --cmd "<test-cmd>"` (checking `.agents/scripts/` then `~/.gemini/config/plugins/my-harness/scripts/`). If `--test-gate` is set or the plan is **High Risk**, pause via `ask_question` so the user can review the RED test cases/assertions before implementing production code. Then implement minimal code to pass.
3. **Micro-validate immediately** after edits:
   - Run `verify_shift_left.py --changed` (checking `.agents/scripts/` then `~/.gemini/config/plugins/my-harness/scripts/`).
   - Run the task's `MICRO_VALIDATE` (or fast type-check + targeted test). Fix any failure before moving on.
4. Log deviations (**WHAT** and **WHY**) for the final report.

### Token & Validation Loop Hygiene
Keep multi-turn context lean ($O(\text{turns} \times \text{context})$):
- **Single active build & clean kill**: never launch a second build, lint, or test command while another Cargo/build task is still running (causes lock contention and multi-minute stalls). If you cancel an active build via `manage_task(kill)`, wait for cancellation confirmation before launching the replacement command.
- **Compile-first, wrapper consistency & targeted failure re-runs**: prefer the project's canonical verification wrapper (e.g., `scripts/verify.* --check`, `--clippy-only`, `--filter <tests>`) over bare build commands so linker and environment flags stay uniform (use `cargo check -p <crate> --tests --quiet` or `npm run type-check` when no wrapper exists). Use `--check` / `--clippy-only` during compile and lint-fix iterations; when a full suite fails on 1–3 tests, re-run only those failing tests (`--filter <failing_tests>`) until green; reserve full workspace lint+test wrappers for the final gate, and do not redundantly chain `verify_shift_left.py` around wrappers that already run it.
- **Timeout guard on builds/tests**: pass `NotificationTimeoutSeconds` (e.g., `180`–`300`) on `run_command` calls for test suites and builds so hung tests wake you up automatically instead of blocking indefinitely.
- **Batch tool calls**: group independent `read_file` / `git grep` calls in one turn, use `edit_file`'s `Edits: [...]` for multiple hunks in one file, and pass multiple test filters in one `cargo test` call (`-- filter1 filter2`).
- **No background task polling**: when a command backgrounds, do **NOT** call `manage_task(status)` to poll — either do read-only prep for the next task or end your turn and wait for reactive wakeup.
- **Quiet passing output**: prefer `--quiet` / `-q` test flags so passing tests emit compact summaries.
- **Targeted reads**: use `git grep -n -C 5` (flags *before* pattern) to locate exact line ranges before reading large files.
- **Context budget**: for large plans (4+ tasks), suggest `/compact` before Phase 4.5/Phase 6 or split cross-crate work into smaller PRs.

---

## Phase 4 — VALIDATE (No Artifact, No Pass)

Run the full verification suite via `capture_evidence.py record --plan <name> --step <id> --phase <phase> --ac <ACs> --cmd "<cmd>"` (never hand-type `Pass` without machine-recorded evidence):
- **Level 0**: `verify_shift_left.py --changed` (zero architectural/pattern violations).
- **Level 1**: Type check & lint (`verify_shift_left.py --lint --type-check`, or native `cargo clippy --workspace --all-targets -- -D warnings`, `npm run lint`, etc.).
- **Level 2**: Full unit test suite (`--quiet` / `-q`).
- **Level 3–5 (Backend & UI Proof)**:
  - **Backend / Logic**: build check + real-boundary integration/trace command (`--phase integration`, happy + unhappy path).
  - **UI (Web)**: capture state screenshots + zero console/4xx-5xx errors via Chrome DevTools/Playwright (`--phase ui --artifact <screenshot-path>`).
  - **UI (Native / GPUI)**: headless UI tests (`#[gpui::test]` asserting state/focus/scroll/bounds) + visual snapshot artifact when available, or explicit numbered steps in `Unverified / Human Check Required`.
- Run `capture_evidence.py verify --plan <name> --require-red --allow-dirty` before Phase 6; after committing in Phase 6, ensure evidence matches `HEAD` SHA (`capture_evidence.py verify --plan <name> --require-red`) before opening a PR in Phase 7.

---

## Phase 4.5 — REVIEW, SIMPLIFY & ADAPT (Self-Healing Loop)

Classify risk before reviewing:
- **Low risk** (docs, copy, styling, isolated UI tweaks): static checks + normal critic audit.
- **High risk** (concurrency/async, persistence/migrations, IPC/network, auth/permissions, parsers/validators, destructive ops): critic **must also** check for and propose runnable unhappy-path tests (burst/parallel calls, idempotency, timeouts/cancellations, malformed/empty/extreme inputs, cross-environment assumptions).

Delegate semantic review of the uncommitted working tree (`git status --short`, `git diff HEAD`, plus untracked files) to an isolated **Fresh-Context Critic Subagent** via `invoke_subagent`:
- **Role**: `Code Critic & Quality Auditor` | **TypeName**: `research`
- **Prompt**: include Plan Summary, Acceptance Criteria, risk tier, diff/untracked files, and audit rubric (Security, Architecture & Boundaries, Reuse/DRY, Code Smells, `simplifier` & `anti-slop` targets — zero dead code or `allow(dead_code)` band-aids, plus adversarial unhappy-path gaps for high-risk changes). Request `APPROVE | ADAPT_REQUIRED | ESCALATE` + `[CRITICAL|HIGH|MEDIUM|LOW] file:line — Category / Issue / Adaptation`.

**Severity-Tiered Remediation**:
- **CRITICAL / HIGH**: mandatory auto-adapt (test + fix + re-verify); block commit if unresolved.
- **MEDIUM**: auto-adapt & simplify (behavior-preserving) and re-verify.
- **LOW**: log in report under *Self-Review & Adaptation Log* (no churn).

**Bounded Convergence (Max 2 Passes)**:
- **Fast Path**: if Pass 1 has 0 `CRITICAL`/`HIGH`/`MEDIUM` findings, proceed to Phase 5.
- **Pass 2 (Mandatory Post-Adaptation Re-Verification)**: if Pass 1 edited *any* file, you **MUST** re-run `verify_shift_left.py --changed` plus compile/targeted tests (and full Phase 4 if non-trivial) BEFORE proceeding to Phase 5/6. Never commit unverified post-review edits.
- **Circuit Breaker**: after 2 passes, if any `CRITICAL`/`HIGH` blocker remains or conflicts with the plan, escalate via `ask_question`.

---

## Phase 5 — REPORT & ARCHIVE

1. Write `.agents/PRPs/reports/{plan-name}-report.md` following [`resources/report-template.md`](./resources/report-template.md), embedding `capture_evidence.py render --plan <name>` into `## AC-to-Evidence Matrix` and listing any machine-unverified checks under `## Unverified / Human Check Required`.
2. Update source PRD phase status to `complete` (if applicable).
3. Run `python .agents/scripts/curate_knowledge.py --persist` (if script exists).
4. Archive plan to `.agents/PRPs/plans/completed/`.

---

## Phase 6 — COMMIT

1. Check Spike/Local/`--no-commit` flags (see Phase 1). Revert any temporary local dev overrides.
2. Stage all changes (`git add -A`) and inspect `git diff --cached --stat`.
3. Commit with a conventional message (`{type}: {imperative lowercase description <72 chars, no trailing period}`) and capture `git rev-parse --short HEAD`.
4. If Spike/Local mode is active, **SKIP Phase 7 & Phase 9** and print the `[Spike Completed]` banner.

---

## Phase 7 — PR

1. Verify preconditions: current branch `≠ <base-branch>`, clean working tree, commits ahead of `origin/<base-branch>`.
2. Check for an existing PR (`gh pr view --json number,url`). If one exists, run `git push origin HEAD` and go to Phase 8.
3. Discover `.github/PULL_REQUEST_TEMPLATE*` (fallback: `resources/templates-and-reference.md`). For linked `GitHub Issue #<issue>`, include `Closes #<issue>`, verified `- [x]` Acceptance Criteria, the SHA-bound `## AC-to-Evidence Matrix` (`capture_evidence.py render`), and `## Unverified / Human Check Required`.
4. Push (`git push -u origin HEAD`; if diverged, `git fetch origin && git rebase origin/<base-branch>` then push).
5. Write the PR body to a temporary/scratch file and create via `gh pr create --title "{title}" --base <base-branch> --body-file <path>` (never inline multi-line `--body` on Windows PowerShell 5.1).
6. Verify PR metadata and check `gh repo view --json defaultBranchRef --jq .defaultBranchRef.name`:
   - If `<base-branch>` equals the default branch and `closingIssuesReferences` is empty, `gh pr edit` to ensure `Closes #<issue>` links.
   - If `<base-branch>` is non-default (e.g. `feat/*`), post `gh issue comment <issue> --body "Linked PR #<pr-number> (targeting \`<base-branch>\`): <pr-url>"`.
   - If `gh` is unavailable, report the manual PR URL after pushing.

---

## Phase 8 — OUTPUT

Report completion concisely (template in `resources/templates-and-reference.md`): Plan archived, Branch, Validation Summary (`REVIEW_ADAPT_PASS`), Commit hash, PR link, Artifacts, and Next Steps.

---

## Phase 9 — MERGE, CLOSE ISSUE & FOLLOW-UP TRIAGE

*(Skip entirely in Spike/Local/`--no-commit` mode.)*
1. **Follow-up triage**: harvest deferred findings/deviations/out-of-scope edge cases; if any exist, prompt via `ask_question` (`is_multi_select: true`), create selected issues via `gh issue create --body-file`, add to Project (`gh project item-add`), and record in the report.
2. **Merge & close** (when user confirms or `--merge`):
   - Verify `gh pr checks <number>`, then `gh pr merge <number> --squash --delete-branch` and sync `<base-branch>`.
   - If linked issue `#<issue>` is still `OPEN` (e.g. non-default base branch), run `gh issue close <issue> --reason completed --comment "Resolved by merged PR #<pr-number> into \`<base-branch>\`."`.
   - Run `gh_project.py set-status <ISSUE_NUMBER> Done` and (if `Parent Epic` linked) `gh_project.py rollup-epic <EPIC_NUMBER>`.

---

## Success Criteria

`TASKS_COMPLETE` · `TYPES_PASS` · `LINT_PASS` · `TESTS_PASS` · `BUILD_PASS` · `REVIEW_ADAPT_PASS` · `REPORT_CREATED` · `PLAN_ARCHIVED` · `COMMITTED` · `PR_CREATED`
