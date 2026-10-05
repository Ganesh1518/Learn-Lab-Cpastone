# Claude Harness Engine v1 — Design Reference

## System Architecture

The Claude Harness Engine orchestrates a GAN-inspired loop: **Generator → Evaluator → Design Critic (ratchet) → PR**.

```
┌─────────────────────────────────────────────────────────────┐
│                        User / CI                            │
│                  slash commands or hooks                    │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                   Orchestrator (Claude)                      │
│  /brd → /spec → /design → /build → /implement → /evaluate   │
└──┬──────────────┬──────────────┬──────────────┬──────────────┘
   │              │              │              │
   ▼              ▼              ▼              ▼
Planner       Generator    Evaluator    Design-Critic
   │              │              │              │
   └──────────────┴──────────────┴──────────────┘
                  │
        ┌─────────▼──────────┐
        │   State Layer      │
        │ features.json      │
        │ claude-progress.   │
        │ learned-rules.md   │
        │ failures.md        │
        │ iteration-log.md   │
        └────────────────────┘
```

---

## Karpathy Ratchet Loop

Quality only moves forward via iterative improvement:

```
        ┌──────────────────────────────────┐
        │       Feature Story (AC-NN)       │
        │  Acceptance Criteria + Test Plan  │
        └──────────────────┬────────────────┘
                           │
        ┌──────────────────▼────────────────┐
        │       Generator Agent             │
        │  - Write failing test (RED)       │
        │  - Implement feature (GREEN)      │
        │  - Refactor for clarity           │
        │  - Commit to feature branch       │
        └──────────────────┬────────────────┘
                           │
        ┌──────────────────▼────────────────┐
        │      Evaluator Agent              │◄──────────────┐
        │  - Run test suite (pytest)        │               │
        │  - Run architecture tests         │               │
        │  - Run Playwright E2E             │               │
        │  - Verify sprint contract         │               │
        │  - Score design quality (Opus)    │               │
        └──────────────────┬────────────────┘               │
                           │                                │
               score ≥ threshold?                           │
                    /              \                        │
                  Yes                No                     │
                   │                 │                      │
        ┌──────────▼──┐  ┌──────────▼──────────┐           │
        │   PASS      │  │  Design Critic      │           │
        │ Ready for   │  │  - Suggest fix      │           │
        │ PR merge    │  │  - Highlight issues │           │
        │ ✓           │  │  - Iterate limit=5  │           │
        └─────────────┘  └──────────┬──────────┘           │
                                    │                       │
                            ┌───────▼────────┐             │
                            │  Generator     │─────────────┘
                            │  applies fix   │  (up to 5 times)
                            └────────────────┘
```

**Result:** Features only merge when passing tests + design scoring + contract verification.

---

## Agent Roles (7)

| Agent | Specialization | Model | Input | Output |
|-------|-----------------|-------|-------|--------|
| **planner** | Story decomposition, BRD, specs | Opus | User narrative | specs/, features.json, dependency graph |
| **generator** | Code + tests implementation | Sonnet | Specs + AC | Feature branches, PRs, agent logs |
| **evaluator** | Contract verification, scoring | Opus | Running app, tests | Pass/Fail verdict, coverage report, design scores |
| **design-critic** | Design scoring (GAN) | Opus | Screenshots, mockups | Scores (0–10 per criterion), fixes suggested |
| **ui-designer** | React mockups, Tailwind prototypes | Sonnet | API contracts, AC | HTML mockups, Storybook components |
| **test-engineer** | Test plan, E2E authoring | Sonnet | AC, API specs | Test cases, Playwright scripts, data fixtures |
| **security-reviewer** | OWASP scanning | Sonnet | Source code | Vuln report, remediation guide |

---

## Hook Execution Order (12)

Hooks enforce constraints throughout the pipeline:

| # | Hook | File | Trigger | Purpose |
|---|------|------|---------|---------|
| 1 | **protect-env** | `.claude/hooks/protect-env.js` | Pre-write | Blocks writes to `.env*` files |
| 2 | **detect-secrets** | `.claude/hooks/detect-secrets.js` | Pre-commit | Detects leaked API keys, tokens, passwords |
| 3 | **scope-directory** | `.claude/hooks/scope-directory.js` | File write | Blocks writes outside project boundary |
| 4 | **enforce-length-pre** | `.claude/hooks/enforce-length-pre.js` | Pre-write | Warns if file will exceed 300 lines |
| 5 | **lint-on-save** | `.claude/hooks/lint-on-save.js` | Post-write | `ruff check --fix` (Python), `eslint --fix` (TS) |
| 6 | **typecheck** | `.claude/hooks/typecheck.js` | Post-write | `mypy` (Python), `tsc` (TypeScript) |
| 7 | **check-architecture** | `.claude/hooks/check-architecture.js` | Post-write | `import-linter check` (Python), `dependency-cruiser` (TS) |
| 8 | **check-function-length** | `.claude/hooks/check-function-length.js` | Post-write | Enforces < 50 lines per function |
| 9 | **check-file-length** | `.claude/hooks/check-file-length.js` | Post-write | Enforces < 300 lines per file |
| 10 | **track-writes** | `.claude/hooks/track-writes.js` | Post-write | Logs changes to `claude-progress.txt` |
| 11 | **pre-commit-gate** | `.claude/hooks/pre-commit-gate.js` | Pre-commit | Blocks commits with type errors or lint failures |
| 12 | **sprint-contract-gate** | `.claude/hooks/sprint-contract-gate.js` | Pre-build | Blocks `/build` until all sprints `approved: true` |

---

## State Files

Persistent state for session recovery and ratchet memory:

| File | Purpose | Ownership | Mutated By |
|------|---------|-----------|-----------|
| `project-manifest.json` | Configuration source of truth | User (init) | Read-only during builds |
| `features.json` | Feature registry with status | Generator | All agents |
| `claude-progress.txt` | Session progress snapshot | Orchestrator | All agents |
| `learned-rules.md` | Accumulated rules from failures | Agents | `/auto` (ratchet memory) |
| `failures.md` | Failure log for pattern analysis | Evaluator | `/auto` (heal loops) |
| `iteration-log.md` | Evaluator iteration history per feature | Evaluator | `/evaluate`, `/review` |
| `eval-scores.json` | Design scores per component per iteration | Design-critic | GAN loop |
| `coverage-baseline.txt` | Test coverage baseline | Test-engineer | Coverage regression detection |

---

## Sprint Contract Format

A sprint contract defines an atomic unit of work that must pass evaluation together:

```json
{
  "contract_id": "group-01",
  "group_name": "Authentication & Course Lifecycle",
  "stories": ["AC-02", "AC-04", "AC-08"],
  "acceptance_criteria": [
    "AC-02: Instructor can create courses in DRAFT",
    "AC-04: Admin can publish DRAFT → PUBLISHED",
    "AC-08: Invalid state transitions rejected"
  ],
  "dependencies": [],
  "estimated_complexity": "medium",
  "test_plan": {
    "unit_tests": [
      "tests/test_course_creation.py::test_create_draft_course",
      "tests/test_course_publication.py::test_publish_course",
      "tests/test_course_state_machine.py::test_invalid_transition"
    ],
    "e2e_tests": [
      "e2e/course_authoring.spec.ts"
    ],
    "coverage_threshold": 85
  },
  "approved": false,
  "approval_date": null,
  "approved_by": null
}
```

Evaluator checks:
- All tests pass (unit + E2E)
- Coverage ≥ threshold
- Architecture tests pass
- Design scores ≥ 7 (if UI)
- No security vulnerabilities

Once `approved: true`, PR can merge.

---

## Quality Principles (6)

1. **Correctness First** — All tests must pass before feature is done; no skipped tests
2. **Type Safety** — Strict typing enforced by hooks on every save; zero `any` types
3. **Layered Architecture** — One-way dependencies enforced by `import-linter`; no circular imports
4. **Test Coverage** — ≥ 80% coverage required; regression detected and blocked
5. **Security by Default** — Secrets detection on every commit; `.env` files protected
6. **Iterative Quality** — Karpathy ratchet ensures no regressions; quality only moves forward

---

## Execution Modes (4)

Run `/auto --mode=<mode>` to loop autonomously:

| Mode | Behavior | Use Case |
|------|----------|----------|
| **full** | Sequential: generate → evaluate → ratchet | Complete feature cycles; default |
| **lean** | Skip design-critic; fast feedback loop | Tight deadline; less iteration |
| **solo** | Single story at a time; explicit user approval | Precise control; debugging |
| **turbo** | Parallel teams, aggressive ratchet (3 iterations) | Large story groups; known-good patterns |

---

## Example Flow: /build

```bash
/build
├─ 1. Interview (BRD)        ← /brd skill
│  └ Generates: specs/brd/
├─ 2. Specification          ← /spec skill
│  └ Generates: specs/stories/, features.json, dependency graph
├─ 3. Design & Mockups       ← /design skill
│  └ Generates: specs/design/mockups/, API contracts
├─ 4. Implementation         ← /implement skill + generator agents
│  ├ Per story: test RED → code GREEN → refactor
│  ├ Parallel teams (if turbo mode)
│  └ Generates: backend/src/, frontend/src/, backend/tests/
├─ 5. Testing                ← /test skill + test-engineer agent
│  └ Generates: backend/tests/, e2e/, coverage report
├─ 6. Evaluation             ← /evaluate skill + evaluator agent
│  ├ Run app, verify AC
│  ├ Check coverage
│  ├ Run architecture tests
│  └ Report: PASS or FAIL
├─ 7. Security Review        ← security-reviewer agent
│  └ Report: OWASP vulnerabilities
└─ 8. PR & Merge             ← Blocked until all pass
   └ Create PR with evidence; merge when approved
```

---

## Session Chaining (Multi-Context-Window)

When a feature spans multiple LLM context windows:

1. **Checkpoint:** `claude-progress.txt` saves current state
2. **Recovery:** Next session loads checkpoint
3. **Resume:** `learned-rules.md` carries forward rules from failures
4. **Ratchet Memory:** Design scores and iteration history preserved

Example:
```bash
# Session 1: Build AC-01 (enrollment)
/build --stories AC-01
# ... context filled ...
# Checkpoint saved: Group-01 at 50% completion

# Session 2: Resume from checkpoint
/auto --resume
# Loads claude-progress.txt
# Resumes at Group-01
# Generates remaining stories
```

---

## Superpowers Integration

Harness integrates 5 Superpowers skills at key pipeline stages:

| Stage | Skill | Purpose |
|-------|-------|---------|
| BRD / Design | `brainstorming` | Explore design alternatives before committing |
| Code Gen | `test-driven-development` | Enforces red-green-refactor in every agent |
| Debug / Heal | `systematic-debugging` | Root-cause analysis before fixing |
| Review | `verification-before-completion` | Evidence-based pass criteria |
| Optimization | `writing-plans` | Structured planning for complex refactors |

---

## Coding Principles (Karpathy Guidelines)

These rules apply to all generated code and agent behavior:

### 1. Think Before Coding
- State assumptions explicitly
- If uncertain, ask the user
- Push back on unnecessary complexity

### 2. Simplicity First
- Minimum code that solves the stated problem
- No unrequested features or premature abstractions
- The bar: would an experienced engineer approve this?

### 3. Surgical Changes
- Modify only what's requested
- Don't "improve" adjacent code
- Match existing style
- Remove only the dead code YOUR changes created

### 4. Goal-Driven Execution
- Transform vague goals into verifiable success criteria
- Plan multi-step work with clear checkpoints
- Loop toward measurable outcomes

---

## Troubleshooting

| Symptom | Cause | Remedy |
|---------|-------|--------|
| Tests failing in hook | Type error or lint | Fix error, retry save |
| Sprint contract rejected | Coverage < threshold | Add tests, re-run pytest --cov |
| Design-critic loops 5+ times | Spec underspecified | Revisit AC, clarify requirements |
| Agent spawn fails | Missing .claude/agents/name.md | Check AGENTS.md, verify registration |
| `/auto` stalls | Generator stuck on AC | Check learned-rules.md, manual debug required |

---

**See CLAUDE.md for LearnLab-specific rules and commands.**
**See .claude/program.md for human control knobs.**
