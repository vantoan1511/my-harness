# Review & Anti-Slop Craft Rules

Focus review effort on **high-blast-radius boundaries and falsifiable evidence**, not line-by-line narration. Load `code-review` or `anti-slop` skills for full rubrics.

## Anti-Slop Craft Rules (Always-On)

- **No additive band-aids**: Fix root structure instead of stacking special-case flags or patch branches.
- **No speculative abstractions**: Do not add single-use helpers, wrappers, or interfaces without ≥2 concrete callers or a real boundary.
- **No defensive bloat inside trust boundaries**: Validate at external edges; trust type contracts internally.
- **No error swallowing**: Fail fast with context instead of catching errors to return dummy defaults.
- **No narrator comments**: Document only non-obvious *why* or invariants.
- **Match repo exemplars**: Mirror existing native conventions, naming, and error idioms.

## Mandatory Auto-Trigger & Evidence Standard

- **When coding / refactoring** non-trivial changes (new logic, bug fixes, or edits spanning ≥2 files): load and follow the `anti-slop` skill (exemplar lock, invariant lock, bounded Self-Audit & Auto-Fix loop on `git diff`).
- **When reviewing code** (local diff or PR): audit against the `anti-slop` 8-Point Slop Audit Rubric plus security, architecture boundaries, and high-risk areas (auth/permissions, migrations/schemas, concurrency/locks, IPC/network, destructive ops, dependencies).
- **Evidence-First PRs**: Report changed contracts, unhappy paths tested, untested/known risks, and rollback path — not prose claims.
