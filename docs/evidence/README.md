# Evidence — Capstone Submission Records

Recording evidence of AI-native engineering practices for BC-AINE-011 capstone rubric.

---

## Rubric Alignment

### 40 marks: Claude Code Specs
- [ ] `specs/app_spec.md` with explicit Acceptance Criteria sections ← see specs/app_spec.md
- [ ] Layered CLAUDE.md hierarchy ← see root CLAUDE.md
- [ ] `AGENTS.md` table of contents ← see AGENTS.md
- [ ] 2+ project-specific skills ← `.claude/skills/quiz-grader/`, `.claude/skills/progress-aggregator/`, etc.
- [ ] 2+ project-specific agents ← `.claude/agents/quiz-grader-agent.md`, `.claude/agents/progress-tracker-agent.md`, etc.
- [ ] 2+ project-specific commands ← `/check-ac`, `/validate-course-state`, `/audit-roles`, `/capstone-audit`
- [ ] 2+ project-specific hooks ← `role-boundary-check`, `attempt-immutability-check`, `course-publish-gate`, etc.
- [ ] 1+ programmatic Claude Agent SDK usage ← (to be recorded in scripts/)
- [ ] Playwright MCP configured ← `.mcp.json` (to be generated)
- [ ] Debugging log/post-mortem ← docs/fix-loops/README.md, docs/knowledge-deposits.md

### 20 marks: Business Understanding
- [ ] `docs/business-case.md` ← see docs/business-case.md
- [ ] 4+ domain validators ← (to be generated in backend/src/domain/)
- [ ] Responsive UI layout ← (to be verified by design-critic agent)
- [ ] 4+ testable acceptance criteria ← AC-01 through AC-10 in specs/app_spec.md

### 8 marks: Architectural Discipline
- [ ] Architecture test directory (3+ tests) ← backend/tests/architecture/
- [ ] ArchUnit / import-linter enforcing layering ← `.claude/hooks/check-architecture.js` runs `import-linter check`
- [ ] `docs/tdd.md` with red-green-refactor ← see docs/tdd.md
- [ ] 10+ test files in git history ← (to be accumulated during implementation)

### 26 marks: Technical Implementation
- [ ] `docs/architecture.md` with diagram ← see docs/architecture.md
- [ ] 3000+ lines meaningful generated code ← (to be counted post-generation)
- [ ] Playwright UI validation (snapshot dir) ← e2e/
- [ ] Tests tagged with AC IDs ← `test_ac_01_*`, `test_ac_02_*`, etc.
- [ ] 20+ unit tests ← (to be generated in backend/tests/)
- [ ] Coverage ≥ 80% ← (enforced by CI, coverage report in .gitlab-ci.yml artifacts)

### 6 marks: CI/CD
- [ ] `.gitlab-ci.yml` with build + test ← see .gitlab-ci.yml
- [ ] Claude Code Action / equivalent ← (Harness Engine integration via hooks)
- [ ] 3+ PR-driven merges to main ← (recorded in git log)

---

## Submission Checklist

Before submitting:

- [ ] All AC-01 through AC-10 have passing tests
- [ ] Coverage ≥ 80% (report in `.gitlab-ci.yml` artifacts)
- [ ] `/capstone-audit` reports PASS
- [ ] 3+ PR merges to main in git history
- [ ] Zero direct commits to main (all changes via PR)
- [ ] Backend type-check: `mypy src/ --strict` passing
- [ ] Frontend type-check: `npm run typecheck` passing
- [ ] Linting: `ruff check .` and `npm run lint` passing
- [ ] Architecture tests: `import-linter check` passing
- [ ] No secrets in git history (`.secrets.baseline` clean)
- [ ] README.md complete with quick-start instructions
- [ ] `docs/architecture.md` with diagrams
- [ ] `docs/tdd.md` with examples
- [ ] `docs/knowledge-deposits.md` with lessons learned
- [ ] Playwright E2E tests in e2e/ directory

---

## Recording Evidence

As development progresses, record:

1. **PR Numbers:** Link to merged feature PRs (e.g., #1, #2, #3, ...)
2. **Test Coverage:** Snapshot coverage reports from CI
3. **Agent Logs:** Save agent execution transcripts from `/build`, `/auto` runs
4. **Decision Rationale:** Document in `docs/architecture.md`, `docs/knowledge-deposits.md`
5. **Architecture Decisions:** Record in `docs/` as they're made
6. **Bugs & Fixes:** Document in `docs/fix-loops/` as `/auto` fixes them

---

## Evidence Template

For each major decision or milestone:

```markdown
## {Title}

**Date:** YYYY-MM-DD
**Decision:** What was decided and why
**Evidence:**
- File: {path/to/file}
- Commit: {hash}
- Test: {test_path::test_name}
- PR: #{number}

**Rationale:** Why this decision (links to business-case.md, specs)
```

---

## Repository Structure for Evidence

```
docs/
├── evidence/
│   ├── README.md             (this file)
│   ├── quiz-grading.md       (AC-05 design decision)
│   ├── progress-tracking.md  (AC-07 design decision)
│   ├── state-machine.md      (AC-08 state diagram)
│   └── rbac-design.md        (NFR-04 access control)
├── architecture.md           (full system design)
├── business-case.md          (problem, users, value)
├── tdd.md                    (TDD examples)
├── knowledge-deposits.md     (lessons learned)
└── fix-loops/
    └── README.md             (autonomous ratchet records)
```

---

**All evidence must be committed to `main` before submission.**
