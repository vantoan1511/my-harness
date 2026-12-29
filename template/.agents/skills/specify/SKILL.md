---
name: specify
description: Transform raw intent into a validated, contract-first specification and shift-left implementation plan through autonomous codebase discovery and interactive clarification.
---

# Specify: Intent → Clarification → Spec → Plan

Turn raw, informal user intent into a validated, contract-first specification and an executable Shift-Left implementation plan in a single streamlined workflow.

```
┌────────────────────────────────────────────────────────────────────────┐
│              ISSUE / INTENT ──► CLEAR? ──► SPEC ──► PLAN               │
│                                                                        │
│  [GitHub Issue #N or User Intent]                                      │
│        │                                                               │
│        ▼                                                               │
│  Phase 1: RECONNAISSANCE (Issue Fetch + Autonomous Exploration)        │
│        • Fetch issue & Parent Epic (`gh issue view`) if #N provided    │
│        • Inspect current Git branch & candidate PR target branches     │
│        • Survey analogous features, APIs, stores, & components         │
│        │                                                               │
│        ▼                                                               │
│  Phase 1.5: THE "CLEAR?" GATE (Definition of Ready Check)              │
│        • Run `gh_project.py check-ready` + decision-fork check         │
│        • Clear? ──Yes──► Auto-default Delivery/PR (ask only if needed) │
│        • Clear? ──No───► Continue to Phase 2 Clarification             │
│        │                                                               │
│        ▼                                                               │
│  Phase 2: CLARIFICATION (Interactive Ambiguity Resolution)             │
│        • Ask targeted technical/UX forks (`ask_question`)              │
│        • Sync clarified AC & notes back to Issue (`gh issue edit`)     │
│        │                                                               │
│        ▼                                                               │
│  Phase 3: SPECIFICATION (Contract-First PRD/Spec)                      │
│        • Define interface contracts, models, schemas, & boundaries     │
│        • Output: `.agents/PRPs/prds/{name}.prd.md` (non-issue only)    │
│        │                                                               │
│        ▼                                                               │
│  Phase 4: SHIFT-LEFT PLAN GENERATION                                   │
│        • Generates `.agents/PRPs/plans/{name}.plan.md`                 │
│        • Embeds Issue/Epic, Branch Name, Auto-Create PR, Base Branch   │
│        │                                                               │
│        ▼                                                               │
│  [Ready to `/implement`]                                               │
└────────────────────────────────────────────────────────────────────────┘
```

---

## When to Activate

- User provides a GitHub Issue reference (`/specify #42` or issue URL) to refine, clarify, and plan.
- User provides an informal, high-level, or underspecified feature request.
- User invokes `/specify <intent>` or `/spec <intent>`.
- User asks to explore a capability before writing code.
- User wants architectural and UX alignment before generating a plan.

---

## Phase 1 — RECONNAISSANCE: Autonomous Information Gathering

**DO NOT ask questions immediately.** Before engaging the user, silently gather deep codebase context (and GitHub Issue context, if an issue is referenced) so every subsequent question is informed, specific, and grounded in repository evidence.

### 0a. GitHub Issue & Epic Ingestion (When Input is `#<issue>` or Issue URL)
- Extract the issue number and inspect the ticket and comments:
  ```bash
  gh issue view <number> --json number,title,body,labels,comments,projectItems
  ```
- If the issue body contains `Part of #<epic>`, also inspect the Parent Epic (`gh issue view <epic> --json number,title,body`) for broader goals and constraints.
- Evaluate Issue Readiness using `gh_project.py`:
  ```bash
  python -c "import os, subprocess, sys; p = '.agents/scripts/gh_project.py'; p = p if os.path.exists(p) else os.path.expanduser('~/.gemini/config/plugins/my-harness/scripts/gh_project.py'); sys.exit(subprocess.call([sys.executable, p, 'check-ready', '<number>']) if os.path.exists(p) else 0)"
  ```

### 0b. Git Branch & PR Target Discovery
Inspect the current Git branch and available branches before asking Delivery & PR Preferences:
```bash
git branch --show-current
git branch -a
```
Identify:
- The current working branch (e.g., `main`, `master`, or an active integration/feature branch like `feat/...`).
- Candidate target branches for a PR (default `main`/`master`, plus any active integration branches `feat/*` or `develop` / `release/*`).

### 0. Consult Curated Knowledge Base
- Inspect `.agents/references/README.md` for relevant Architectural Decision Records (ADRs), canonical recipes, and domain gotchas before searching from scratch.
- Review existing recipes in `.agents/references/recipes/` and gotchas in `.agents/references/gotchas/`.

### 1. Locate Analogous Features & Components
- **Codegraph-First Discovery**: When the `codegraph` MCP server is available, start with 1–2 `codegraph_explore` calls to map relevant symbols, callers, and blast radius *before* opening files. Fall back to `git grep -n "<pattern>" -- <path>` (prefer over `rg` or PowerShell `Select-String`, as `rg` may not be installed on Windows), batch independent `git grep` / `gh issue view` / file-listing lookups into 1–2 compound commands to keep reconnaissance lean (~12–15 turns), and read targeted line ranges instead of sweeping entire files.
- **UI Reference Gate (When UI is involved — Web or Native Desktop / GPUI)**:
  - Inspect analogous views, components, styling, design tokens, and shared layouts.
  - Inspect the target UI component library's stock API/examples (e.g., local Cargo registry source — check the underlying component crate like `gpui-component-*` as well as wrapper crates like `gpui-kit-*`) before designing custom widgets.
  - Identify the existing UI container/chrome system (e.g., workspace tabs/`DockArea`, banners, drawers, dialogs, header bar) and prepare ASCII scene prototypes across all primary states for Phase 2 iterative sign-off (see Phase 2, section `1b`).
  - **Layout & Mutation Stability Check**: For dialogs, drawers, and settings views, note explicit scroll/overflow container bounds and state-update isolation requirements (preventing scroll/focus resets or full-shell re-render jitter when values change).
- If Backend/Data is involved:
  - Inspect existing handlers, endpoints, or data models.
  - Inspect reactive stores, state containers, and domain services.

### 2. Identify Technical, Architectural & Blast-Radius Boundaries
- **Challenge Necessity & Reuse/Delete First**: Can this be solved by configuration, extending an existing module, or simplifying/deleting legacy code instead of adding a new layer?
- **End-to-End Runtime Consumer Trace** *(mandatory for settings, config, and UI controls)*: Verify that every exposed setting or UI control has a real runtime consumer (not just UI ↔ config file persistence). Explicitly mark unwired controls as out-of-scope or include runtime wiring tasks in the plan.
- **Blast Radius**: Trace existing callers, downstream consumers, and backward-compatibility constraints (schema migrations, API contracts, persisted state).
- **Exemplars**: Pick 1–2 exemplary files in the same domain/layer to mirror for naming, error handling, and structure.
- **State & APIs**: Can existing APIs handle this, or are new endpoints/handlers needed? What state needs to be stored (session, cache, DB, config)?

### 3. Extract Unknowns, Trade-offs & Failure Modes
List specific ambiguities and resilience questions that cannot be answered by the code alone:
- **Scope & Non-Goals**: What is strictly in v1 vs. explicitly NOT being built?
- **Trade-offs**: Are there 2 viable approaches (e.g., simple & reversible vs. extensible)? Which trade-off fits best?
- **Failure Modes & Reversibility**: What happens on timeout/network failure, double-submit (idempotency), concurrent writes (race conditions), or partial failure? How do we roll back safely (feature flag / reversible migration)?
- **Placement & UX**: Where should the control/view live? Confirmation dialog vs. instant feedback?

---

## Phase 1.5 — THE "CLEAR?" GATE (Readiness & Fast-Track Decision)

### Blocker & Board Reorganization Gate (MANDATORY before Spec/Plan)

During Phase 1 / Phase 1.5, inspect all `Depends on #<N>` links, open prerequisite issues, and blockers discovered during codebase reconnaissance:

1. **All deliverables blocked**:
   - **STOP immediately** at `/specify` — do NOT generate a `.prd.md` or `.plan.md`.
   - Ensure every blocker exists as its own tracked GitHub Issue on the Project board (creating missing blocker/follow-up issues if needed), update the blocked issue's `### Technical Notes / Dependencies` with `Depends on #<blocker>`, set its status to `Todo`, and recommend resolving the blocker first.
2. **Partially blocked (mix of unblocked + blocked work, e.g. Phase 1 unblocked, Phase 2 blocked)**:
   - **STOP before Phase 4 (Plan Generation)** and reorganize the board first:
     - Split the blocked portion into its own dedicated follow-up GitHub Issue (linked to the same `Parent Epic` and `Depends on #<blocker>`), add it to the Project board (`Todo`), and verify every blocker has its own issue.
     - Narrow the current issue's `### Summary` and `### Acceptance Criteria` strictly to the **unblocked** deliverables so the resulting PR resolves 100% of the issue (`Closes #<issue>`).
   - Confirm the reorganized scope before generating the plan.

Before prompting the user, determine whether requirements are already unambiguous:

- **CLEAR (`is_clear == true` from `gh_project.py check-ready` AND zero unresolved UX/architectural decision forks after codebase reconnaissance AND no unapproved user-facing UI/layout change)**:
  - **UI Gate**: Do **NOT** fast-track past Phase 2 for any user-facing UI, layout, navigation, or interaction change unless the issue already includes an explicit wireframe/screenshot covering all affected states.
  - **Skip redundant technical/UX clarification questions** and **skip creating a duplicate `.prd.md`** when the GitHub Issue + Parent Epic already serve as the authoritative spec.
  - **Delivery & PR Preferences Check**: Auto-default `Branch Name`, `Auto-Create PR: true` (Seamless Mode), and `Base Branch: main`/`master` when working from a protected branch with no competing integration branches (`feat/*`, `develop`, `release/*`). Only prompt via `ask_question` if a real branch/delivery choice exists (see Phase 2, section `1a. Delivery & PR Preferences`).
  - Transition directly to **Phase 4 — PLAN GENERATION** to produce `.agents/PRPs/plans/issue-<number>-{kebab-name}.plan.md` with `- **GitHub Issue**: #<number>`, `- **Parent Epic**: #<epic>`, `- **Branch Name**: ...`, `- **Auto-Create PR**: ...`, and `- **Base Branch**: ...` in Metadata.
- **NOT CLEAR (`is_clear == false` OR unresolved decision forks remain)**:
  - Proceed to **Phase 2 — CLARIFICATION**.

---

## Phase 2 — CLARIFICATION: Interactive Ambiguity Resolution

Engage the user to clarify open questions and resolve decision forks.

### 1. Interactive Questioning via `ask_question`
When decision forks have clear choices, use the interactive `ask_question` tool to present structured choices to the user:

```json
{
  "questions": [
    {
      "question": "Where should the new action be accessible from?",
      "options": [
        "(Recommended) Both in the resource details panel and the table row context menu",
        "Only in the resource details panel",
        "Only as a row action in the resource table"
      ],
      "is_multi_select": false
    },
    {
      "question": "What confirmation behavior do you prefer?",
      "options": [
        "(Recommended) Confirmation modal before triggering action",
        "Immediate trigger with non-blocking toast notification"
      ],
      "is_multi_select": false
    }
  ]
}
```

### 1a. Delivery & PR Preferences (Smart Auto-Default — Ask Only When Ambiguous)
Always persist `Branch Name`, `Auto-Create PR`, and `Base Branch` in the plan's `## Metadata`, but **do not** pad `ask_question` with rubber-stamp delivery questions when the defaults are unambiguous:

- **Auto-Default (Do NOT ask)** when currently on `main`/`master`, no active integration branch (`feat/*`, `develop`, `release/*`) exists, and the user did not mention local-only delivery:
  - `Branch Name`: `feat/issue-<number>-{kebab-name}` (or `fix/issue-<number>-{kebab-name}` / `perf/issue-<number>-{kebab-name}` matching the task type; omit `issue-<number>-` if no issue)
  - `Auto-Create PR`: `true` (**Seamless Mode** — commit, push, and auto-create a GitHub PR)
  - `Base Branch`: `main` (or `master`)
- **Ask via `ask_question` ONLY for the specific dimension(s) that are ambiguous**:
  1. **Working Branch Name (`Branch Name`)** — ask only if already on a non-protected feature branch (confirm reusing `<current-branch>` vs creating a new branch).
  2. **Auto-Create PR (Seamless Mode)** — ask only if the user hinted at local/draft work or a multi-PR slice where `--no-pr` / `--no-commit` might be preferred.
  3. **PR Target Branch (`Base Branch`)** — ask only if **2 or more** candidate target branches exist (e.g., `main` plus an active `feat/*` or `release/*` integration branch). **Never** pass a single-option question to `ask_question` (`options` requires at least 2 items).

*(If asking any of these, combine them with the technical/UX questions above in a single `ask_question` call, always putting `(Recommended)` first. Always echo the chosen/defaulted Delivery & PR Preferences in the Phase 5 Handoff so the user can override via `--no-pr` / `--base` when invoking `/implement`.)*

### 1b. Visual UI Prototyping & Iterative Refinement (Mandatory for UI Changes)
Whenever the request introduces or alters visible UI, layout, chrome, navigation, tabs, banners, dialogs, or interactive state transitions — **or when a user's Phase 2 answer causes a UI paradigm pivot** (e.g., overriding a banner into a tab, or relocating a control to a different shell region):
1. **Recon the Target UI Container First**: If the user pivoted to a UI surface not yet inspected in Phase 1, run targeted recon on that existing container/chrome system (e.g., workspace tab system/`DockArea`, header bar, drawer, dialog). Reuse the canonical container rather than inventing ad-hoc parallel chrome.
2. **Draft Concise ASCII Scene Prototypes**: Present clean ASCII layouts covering every primary application state affected by the feature (e.g., connected vs. disconnected, empty vs. populated, active tab vs. switching tabs, open vs. dismissed) and explicitly name which existing container/components render each region.
3. **Require Explicit UI Sign-Off & Iterate Until Satisfied**: Prompt via `ask_question` for **explicit UI sign-off** (e.g., `(Recommended) UI scenes & layout look good — proceed to plan` vs. `Refine UI layout / scenes`). If the user requests changes, critiques any state/transition, or suggests an alternative layout, **do NOT lock the plan** — update the ASCII scene prototypes (with any needed follow-up recon) and repeat this refinement loop until the user explicitly confirms satisfaction.
4. **Embed Approved Scenes in the Plan**: Carry the final approved ASCII scene prototypes and container-reuse invariants directly into the generated `.plan.md` (and synced GitHub Issue Technical Notes) so `/implement` reproduces the exact agreed UX on the first pass.

### 2. Guiding Principles for Clarification
- Ask at most 2–4 high-impact technical/UX questions at once (plus Delivery & PR Preferences *only* when genuinely ambiguous per section `1a`).
- Always provide a recommended option prefixed with `(Recommended)`.
- Never ask technical questions the codebase already answers (e.g. project framework, theme, language).
- Wait for user response before generating the specification and plan.

### 3. Sync Clarified Spec Back to GitHub Issue (When Working from Issue `#<number>`)
After receiving the user's answers, update the GitHub Issue so it stays the single source of truth with refined `### Summary`, `### Acceptance Criteria` (`- [ ]`), and `### Technical Notes / Dependencies`.
Always write multi-line Markdown bodies to a temporary/scratch file and pass `--body-file` (never inline `--body` or PowerShell here-strings with backticks, which break quoting on Windows PowerShell 5.1):
```bash
# Write updated Markdown body to a temp/scratch file first, then:
gh issue edit <number> --body-file <path-to-issue-body.md>
```

---

## Phase 3 — SPECIFICATION: Contract-First Spec Generation (Standalone / Non-Issue Only)

- **When working from a GitHub Issue `#<number>`**: **Skip creating `.agents/PRPs/prds/{name}.prd.md` by default.** The synced GitHub Issue (updated via `gh issue edit`) + `.plan.md` (which embeds all contracts, invariants, and trade-offs) already serve as the authoritative spec/plan pair — creating a third `.prd.md` file duplicates information that `/implement` does not read.
- **When working from raw user intent (no GitHub Issue) or when the user explicitly requests a PRD**: Synthesize user intent and codebase reconnaissance into a crisp specification saved to:
```
.agents/PRPs/prds/{kebab-case-feature-name}.prd.md
```

### Spec Template (`.prd.md`)

```markdown
# Spec: [Feature Name]

## 1. Intent & Problem Statement
- **User Intent**: [Original raw intent from user]
- **Problem**: [Who is affected, what pain they experience, and why current workaround is insufficient]
- **Target Outcome**: [Observable capability and success metric]

## 2. User Experience & Interactions
- **Placement**: [Exact location in UI: page, panel, toolbar, table, menu]
- **Interaction Flow**:
  1. User clicks ...
  2. System shows ...
  3. Action executes with feedback ...
- **Component Strategy**:
  - Components used: [`Button`, `Dialog`, `Toast`, `Select`, etc.]
  - Tokens used: [`var(--accent)`, `var(--border)`, `var(--bg-panel)`, etc.]

## 3. Contract-First Boundaries

### API / Boundary Contract (if applicable)
```typescript
// Define request/response models, interfaces, or schemas
export interface ActionRequest {
  id: string
  payload: Record<string, unknown>
}

export interface ActionResponse {
  success: boolean
  message: string
}
```

### State & Storage Invariants
- State store / Cache location
- Storage key / DB table
- Default fallback state if offline / empty
- **Concurrency & Lifecycle Invariants** *(for stateful/async UI or mutations)*: overlapping/rapid-click in-flight tracking (sequence ID or ref-count), modal/overlay close races on async completion, and state cleanup on disconnect or context switch.

## 4. Scope Boundaries
- **In Scope (v1)**:
  - [Explicit item 1]
  - [Explicit item 2]
- **Out of Scope (Non-Goals)**:
  - [Explicit item 1 to avoid scope creep]
  - [Explicit item 2]

## 5. Design Trade-offs, Failure Modes & Slicing
- **Blast Radius & Reuse/Delete**: [Callers affected, backward-compatibility constraints, existing utilities reused or legacy code removed]
- **Chosen Trade-off**: [Option chosen vs. alternative rejected, favoring simplicity and reversibility]
- **Failure Modes & Rollback**: [Timeout/network error, double-submit/idempotency, race condition, partial failure, and safe rollback/feature-flag strategy]
- **PR Slicing**: [Single PR, or vertical slices if > ~400 LOC / multi-layer: Slice 1 Prep/Refactor → Slice 2 Core + Tests → Slice 3 Wiring]

## 6. Acceptance Criteria & Verification Contract
Every AC must declare how it will be proven (`[AUTO-TEST]`, `[AUTO-TRACE]`, `[VISUAL]`, or `[MANUAL]`):
- [ ] AC-1 `[AUTO-TEST]`: [Specific testable condition + target test/assertion]
- [ ] AC-2 `[AUTO-TRACE|VISUAL]`: [Real boundary trace command or UI states to capture: empty/loading/error/loaded]
- [ ] AC-3 `[AUTO-TEST]`: Zero architectural violations (`verify_shift_left.py` passes)
```

---

## Phase 4 — PLAN GENERATION: Automatic Shift-Left Implementation Plan

Immediately following specification creation, automatically generate the Shift-Left Implementation Plan so the user can transition directly into execution.

Save the plan to:
```
.agents/PRPs/plans/{kebab-case-feature-name}.plan.md
```

The plan must:
1. Reference the newly created `.prd.md` (or `GitHub Issue #<number>` / `Parent Epic #<epic>`) in its `## Metadata`.
2. Persist the user's **Delivery & PR Preferences** in `## Metadata` so `/implement` and `/pr` execute them automatically in a fresh session:
   - `- **Branch Name**: <branch-name>` (e.g., `feat/issue-<number>-{kebab-name}` or `feat/{kebab-name}`)
   - `- **Auto-Create PR**: true` (Seamless Mode) or `- **Auto-Create PR**: false (local: true)` (Local-Only Mode; append `--no-commit` note if uncommitted mode was chosen)
   - `- **Base Branch**: <target-branch>` (e.g., `main` or `feat/<integration-branch>`)
3. Embed the contracts, **Concurrency & Lifecycle Invariants** (when stateful/async), **Senior Design & Resilience Gate** (blast radius, chosen trade-off, failure modes & rollback, PR slicing), and exemplar files defined in Phase 1–3 so `/implement` executes cleanly without discovering race conditions late in Phase 4.5 review.
4. Define **Step-by-Step Tasks** where each task contains:
   - `ACTION`: concrete edit description
   - `TEST_FIRST`: specific test file path, test name, input fixture, expected assertion
   - `IMPLEMENT`: minimal code instructions to make test pass
   - `MICRO_VALIDATE`: fast check command (`npm test`, `pytest`, `cargo test`, or `verify_shift_left.py --changed` from `.agents/scripts/` or `~/.gemini/config/plugins/my-harness/scripts/`)
5. Include a `## Verification Contract` table mapping every AC to its proof tag (`[AUTO-TEST]`, `[AUTO-TRACE]`, `[VISUAL]`, `[MANUAL]`) and concrete proof target (test name, trace command, UI states, or manual steps), plus the Level 0 Pre-Flight Scanner in validation commands.

---

## Phase 5 — HANDOFF

The output of `/specify` must be **human-scannable first** (plain language, zero jargon dumps) so the user immediately understands *what* is being built/fixed and *how* before running `/implement`. Omit conditional sections (`Root Cause`, `UI Visualization`, `Algorithm`, `Sample Data`, `Risks`, `Blockers`) when they do not apply — never pad with empty filler. Always use blank lines between sections, standard Markdown headings, and bullet lists (`- `):

````markdown
## Specification & Implementation Plan Ready

- **Intent**: [Feature: <short plain-language summary, e.g. Improve Add Cluster UI> | Bug Fix: <short plain-language summary, e.g. Fix cluster connection failure>]
- **Plan**: [name].plan.md *(+ **Spec**: [name].prd.md if created)*
- **Delivery**: Branch `[<branch-name>]` · **Auto-Create PR**: [Yes (Seamless Mode) | No (Local-Only / --no-pr)] · **PR Target Branch**: [<target-branch> | N/A (local-only)]

### Root Cause *(Bug Fix only — omit for Features)*
- [1-2 concise bullets explaining why the bug happens and where]

### Approach
- [1-3 concise bullets explaining the core solution, tailored to Feature vs. Bug Fix]

#### UI Visualization *(required if UI changes — omit otherwise)*
```text
[ASCII layout / before → after mockup for key states]
```

#### Algorithm / Flow *(required if logic/state/control-flow changes — omit otherwise)*
```text
// Concise pseudo-code showing the core logic step-by-step
```

#### Sample Data by Case *(include if data transformation, API payloads, or edge cases apply — omit otherwise)*
| Case | Input | Expected Output |
|---|---|---|
| Happy path | `...` | `...` |
| Edge / Error case | `...` | `...` |

### Risks *(include only if applicable)*
- **[Risk]**: [Impact & mitigation / rollback]

### Blockers *(include only if applicable)*
- **[Blocker]**: [Prerequisite issue, external dependency, or open constraint]

### End-User Behavior & Lifecycle *(include only for user-facing / stateful / migration / updater features)*
- **Upgrade / Migration Path**: [What existing users/installs experience, or N/A]
- **Cleanup / Rollback / Runtime Behavior**: [Artifact cleanup, restart/background behavior, or failure fallback]

> **Recommended Next Step (Clean Context & Low Effort)**:
> 1. Open a **New Conversation** in Antigravity Desktop.
> 2. Switch Model Effort to **Medium** (default for multi-file, cross-crate, or stateful UI plans) or **Low** (only for small, single-module / < 5-file mechanical tasks).
> 3. Copy & paste the prompt below to run `/implement`:
> ```text
> /implement @.agents/PRPs/plans/{name}.plan.md
> ```
> Starting execution in a fresh session eliminates planning clutter, prevents context rot, and reduces LLM response latency.
````

*(When generating the actual handoff, `/implement @.agents/PRPs/plans/{name}.plan.md` automatically picks up `Branch Name`, `Auto-Create PR`, and `Base Branch` from the plan metadata; you may also include explicit `--no-pr` / `--no-commit` / `--base <target-branch>` flags in the command when non-default options were selected.)*

> [!IMPORTANT]
> Never begin implementation or write feature code during `/specify`. The output must end cleanly with this handoff block.

---

## Verification Checklist

Before reporting completion of the specify workflow:
- [ ] Codebase (`codegraph_explore` first when available) and current Git branches (`git branch --show-current`, `git branch -a`) were inspected *before* asking questions.
- [ ] Technical/UX ambiguities were clarified interactively via `ask_question` (and Delivery & PR Preferences were auto-defaulted or confirmed only when genuinely ambiguous, never emitting <2 options).
- [ ] For any UI/layout change (including any Phase 2 UI paradigm pivot), ASCII scene prototypes covering all primary app states received **explicit UI sign-off** after iterating until the user was satisfied, and were embedded into the plan.
- [ ] Every UI/settings control has a verified runtime consumer (or explicit out-of-scope note) and layout/re-render invariants are documented.
- [ ] Interface contracts and data models are explicitly documented in the spec/plan.
- [ ] Linked GitHub Issue was updated via `gh issue edit --body-file` (or standalone `.prd.md` saved to `.agents/PRPs/prds/{name}.prd.md` when no issue exists).
- [ ] Plan was generated and saved to `.agents/PRPs/plans/{name}.plan.md` with `Branch Name`, `Auto-Create PR`, and `Base Branch` in `## Metadata`.
- [ ] Every AC has a concrete **Verification Contract** proof tag (`[AUTO-TEST]`, `[AUTO-TRACE]`, `[VISUAL]`, or `[MANUAL]`) and target.
- [ ] Every task in the plan has a concrete `TEST_FIRST` specification and `MICRO_VALIDATE` command.
- [ ] Phase 5 handoff clearly states the intent (`Feature:` or `Bug Fix:`), root cause (if bug fix), approach (with UI ASCII visual, pseudo-code, and sample data where applicable), risks/blockers (if any), and the copyable `/implement` command.
