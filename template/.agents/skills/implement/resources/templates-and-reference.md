# Implement Skill — Templates & Reference

Load this file on-demand only when you need the default PR body template, final output template, tooling lookup table, or failure-recovery checklist.

## Tooling Detection Table

| File Exists | Tool | Runner |
|---|---|---|
| `bun.lockb` | bun | `bun run` / `bun test` |
| `pnpm-lock.yaml` | pnpm | `pnpm run` / `pnpm test` |
| `yarn.lock` | yarn | `yarn` / `yarn test` |
| `package-lock.json` | npm | `npm run` / `npm test` |
| `pyproject.toml` / `requirements.txt` | uv / pip / pytest | `pytest -q` |
| `Cargo.toml` | cargo | `cargo test --quiet` / `cargo clippy` |
| `go.mod` | go | `go test ./...` / `go vet ./...` |

## Default PR Body Template (when no `.github/PULL_REQUEST_TEMPLATE*` exists)

```markdown
## Summary
{1-2 sentence description from plan summary}

{If an issue/ticket number was found: "Closes #<issue>"}

## Changes
{bulleted list of tasks completed}

## Acceptance Criteria Verified
{checked `- [x]` list from linked GitHub Issue / plan}

## Files Changed
{table or summary of changed files}

## AC-to-Evidence Matrix
{Paste output of `capture_evidence.py render --plan <name>` — SHA-bound, never hand-typed}

## Verification Evidence
- **Risk Tier**: {Low / High — reason}
- **Evidence Bundle**: `.agents/PRPs/evidence/{name}/evidence.json` (verified at `HEAD` SHA)
- **Contracts Changed**: {external APIs/schemas/behaviors changed, or "None"}
- **Unhappy Paths Tested**: {burst/concurrency, idempotency, timeouts, malformed inputs, cross-env — or "N/A (low risk)"}
- **Untested / Known Risks**: {what was NOT verified, or "None"}
- **Rollback**: {revert safety / feature flag / migration reversibility}

## Unverified / Human Check Required
- [ ] {Concrete 2-4 step manual check for anything not machine-verified, or "None"}

## Validation
- Shift-Left Pre-Flight: Passed (zero violations)
- Type Check & Lint: Passed
- Unit Tests: Passed
- Build: Passed
- Self-Review & Adapt Loop: Passed (critic audited, all high/medium findings remediated)

## Artifacts
- Report: `.agents/PRPs/reports/{name}-report.md`
- Completed Plan: `.agents/PRPs/plans/completed/{name}.plan.md`
```

## Phase 8 Output Summary Template

```markdown
## Implementation, Commit & PR Complete

- **Plan**: [plan file path] → archived to completed/
- **Branch**: [current branch name]
- **Status**: [done] All tasks complete, verified, committed, and PR created

### AC-to-Evidence Matrix
{Paste output of `capture_evidence.py render --plan <name>` — SHA-bound, never hand-typed}

## Verification Evidence
- **Risk Tier**: {Low / High — reason}
- **Evidence Bundle**: `.agents/PRPs/evidence/{name}/evidence.json` (verified at `HEAD` SHA)
- **Contracts Changed**: {external APIs/schemas/behaviors changed, or "None"}
- **Unhappy Paths Tested**: {burst/concurrency, idempotency, timeouts, malformed inputs, cross-env — or "N/A (low risk)"}
- **Untested / Known Risks**: {what was NOT verified, or "None"}
- **Rollback**: {revert safety / feature flag / migration reversibility}

## Unverified / Human Check Required
- [ ] {Concrete 2-4 step manual check for anything not machine-verified, or "None"}

### Validation Summary
| Check | Status |
|---|---|
| Shift-Left Pre-Flight | [done] Zero violations |
| Type Check / Lint | [done] |
| Tests | [done] (N written) |
| Build | [done] |
| Self-Review & Adapt | [done] (N findings adapted) |

### Commit & Pull Request
- **Commit**: `{short_hash}` — `{type}: {description}` ({count} file(s) changed)
- **PR**: #{number} — {title} ({head} → {base}) — {url}

### Artifacts
- Report: `.agents/PRPs/reports/{name}-report.md`
- Archived Plan: `.agents/PRPs/plans/completed/{name}.plan.md`

> Next step: Open PR in browser with `gh pr view {number} --web`, or merge via `gh pr merge {number}`.
```

## Failure Recovery Playbook
- **Type Check / Build Fails**: Read error, fix root cause in source file, re-run fast compile check before continuing.
- **Tests Fail**: Determine if bug is in implementation or assertion, fix root cause (usually implementation), re-run targeted test until green.
- **Lint Fails**: Run auto-fix if available, fix remaining warnings manually (never silence dead code with `allow` when it should be deleted), re-run lint until zero warnings.
