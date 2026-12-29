# Implementation Report: [Feature Name]

## Summary
[What was implemented]

## Assessment vs Reality

| Metric | Predicted (Plan) | Actual |
|---|---|---|
| Complexity | [from plan] | [actual] |
| Confidence | [from plan] | [actual] |
| Files Changed | [from plan] | [actual count] |

## Tasks Completed

| # | Task | Status | Notes |
|---|---|---|---|
| 1 | [task name] | [done] Complete | |
| 2 | [task name] | [done] Complete | Deviated — [reason] |

## Validation Results

| Level | Status | Notes |
|---|---|---|
| Pre-Flight Scanner | [done] Pass | Zero violations |
| Static Analysis | [done] Pass | |
| Unit Tests | [done] Pass | N tests written |
| Build | [done] Pass | |
| Integration | [done] Pass | or N/A |
| Edge Cases | [done] Pass | |
| Self-Review & Adapt | [done] Pass | N findings adapted |

## AC-to-Evidence Matrix
<!-- Paste output of `capture_evidence.py render --plan <name>` (SHA-bound; do not hand-type Pass) -->
| AC | Proof Tag | Step / Command | Exit | SHA | Artifacts |
|---|---|---|---|---|---|
| AC-1 | `[AUTO-TEST]` | `[step]` | `0` | `[sha]` | `[path or -]` |

## Verification Evidence
- **Risk Tier**: [Low / High — reason]
- **Evidence Bundle**: `.agents/PRPs/evidence/{plan-name}/evidence.json` (verified at `HEAD` SHA)
- **Contracts Changed**: [external APIs/schemas/behaviors changed, or "None"]
- **Unhappy Paths Tested**: [burst/concurrency, idempotency, timeouts, malformed inputs, cross-env — or "N/A (low risk)"]
- **Untested / Known Risks**: [what was NOT verified and why, or "None"]
- **Rollback**: [revert safety / feature flag / migration reversibility]

## Unverified / Human Check Required
- [ ] [Explicit manual step 1 for anything machine checks could not prove (e.g. visual DPI feel, animation, live external service), or "None — 100% machine-verified"]

## Self-Review & Adaptation Log

| # | Severity | File | Issue | Adaptation Applied | Status |
|---|---|---|---|---|---|
| 1 | [HIGH/MEDIUM/LOW] | `path/to/file` | [finding] | [fix applied or logged] | [done] Adapted / Logged |

## Files Changed

| File | Action | Lines |
|---|---|---|
| `path/to/file` | CREATED | +N |
| `path/to/file` | UPDATED | +N / -M |

## Deviations from Plan
[List any deviations with WHAT and WHY, or "None"]

## Issues Encountered
[List any problems and how they were resolved, or "None"]

## Tests Written

| Test File | Tests | Coverage |
|---|---|---|
| `path/to/test` | N tests | [area covered] |

## Knowledge Base Updates (Self-Improving)
[List any new gotchas, architectural decisions, or recipes contributed to `.agents/references/`, or "None"]

## Known Issues & Follow-Up Tickets
[List any discovered known issues, deferred edge cases, and newly created follow-up GitHub Issue `#<number>` links, or "None"]

## Next Steps
- [ ] Review PR: [PR URL or #<number>]
- [ ] Automated review: Already completed via Phase 4.5 Self-Review & Adapt Loop
- [ ] Merge PR when approved
