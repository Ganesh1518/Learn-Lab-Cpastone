# LearnLab — Agent Directory

All Claude Code agents for the LearnLab project.

---

## Harness Engine Agents (7)

| Agent | Responsibility | Scope | Source |
|-------|-----------------|-------|--------|
| **planner** | Business requirements, story decomposition, dependency graph | Planning phase (`/brd`, `/spec`) | `.claude/agents/planner.md` |
| **generator** | Code + tests implementation, spawns agent teams | Implementation phase (`/implement`, `/build`) | `.claude/agents/generator.md` |
| **evaluator** | Runs app, verifies sprint contracts, AC, coverage | Evaluation phase (`/evaluate`, `/review`) | `.claude/agents/evaluator.md` |
| **design-critic** | Design scoring (GAN), iterative improvement feedback | Design phase (`/design`), ratchet loop | `.claude/agents/design-critic.md` |
| **ui-designer** | React+Tailwind mockups, design tokens | Design phase (`/design`) | `.claude/agents/ui-designer.md` |
| **test-engineer** | Test plans, Playwright E2E, test data fixtures | Test phase (`/test`) | `.claude/agents/test-engineer.md` |
| **security-reviewer** | OWASP vulnerability scanning, secrets detection | Review phase (`/review`) | `.claude/agents/security-reviewer.md` |

---

## Project-Specific Agents (7)

Custom agents for LearnLab domain logic and validation.

| Agent | Responsibility | Scope | Source |
|-------|-----------------|-------|--------|
| **quiz-grader-agent** | Quiz grading logic, MCQ/TRUE-FALSE scoring, deterministic percentages | Quiz engine (`AC-05`, `AC-06`) | `.claude/agents/quiz-grader-agent.md` |
| **progress-tracker-agent** | Progress computation, completion %, snapshots, historical data | Progress tracking (`AC-07`, `AC-09`) | `.claude/agents/progress-tracker-agent.md` |
| **course-publisher-agent** | Course publication workflow, DRAFT→PUBLISHED transitions, governance | Course publication (`AC-04`) | `.claude/agents/course-publisher-agent.md` |
| **enrollment-manager-agent** | Enrollment validation, deduplication, learner-course binding | Enrollment (`AC-01`, `AC-02`) | `.claude/agents/enrollment-manager-agent.md` |
| **state-machine-validator-agent** | Course state machine (DRAFT→PUBLISHED→UNPUBLISHED→ARCHIVED), transition rules | State validation (`AC-08`) | `.claude/agents/state-machine-validator-agent.md` |
| **architect-author-agent** | Architecture documentation, layer enforcement, design rationale | Architecture (`AC-08` verification) | `.claude/agents/architect-author-agent.md` |
| **test-engineer-agent** | Test plan extension for LearnLab-specific scenarios | Testing (`/test` phase) | `.claude/agents/test-engineer-agent.md` |

---

## Agent Invocation Map

### By Command

| Skill / Command | Agents Invoked |
|-----------------|----------------|
| `/brd` | planner + brainstorming |
| `/spec` | planner |
| `/design` | ui-designer + design-critic (iterative) + architect-author-agent |
| `/implement` | generator + (quiz-grader-agent, progress-tracker-agent, course-publisher-agent, enrollment-manager-agent, state-machine-validator-agent) in parallel teams |
| `/test` | test-engineer + test-engineer-agent |
| `/evaluate` | evaluator + design-critic (if UI) |
| `/review` | evaluator + security-reviewer + architect-author-agent |
| `/auto` | generator → evaluator → (optional: design-critic if ratcheting) → (optional: fix-issue agents) |
| `/check-ac` | evaluator (check test coverage) |
| `/validate-course-state` | state-machine-validator-agent |
| `/audit-roles` | architect-author-agent + security-reviewer |
| `/capstone-audit` | evaluator + architect-author-agent + test-engineer-agent |

### By Feature (AC)

| AC | Agents | Phase |
|----|--------|-------|
| **AC-01** (Enrollment) | enrollment-manager-agent, test-engineer-agent | `/implement`, `/test`, `/evaluate` |
| **AC-02** (Course Creation) | generator, architect-author-agent | `/implement`, `/review` |
| **AC-03** (Content Authoring) | generator, test-engineer-agent | `/implement`, `/test` |
| **AC-04** (Publication) | course-publisher-agent, state-machine-validator-agent | `/implement`, `/validate-course-state` |
| **AC-05** (Quiz Engine) | quiz-grader-agent, test-engineer-agent | `/implement`, `/test` |
| **AC-06** (Multi-Attempt) | quiz-grader-agent, progress-tracker-agent | `/implement`, `/evaluate` |
| **AC-07** (Progress Tracking) | progress-tracker-agent, test-engineer-agent | `/implement`, `/test` |
| **AC-08** (State Machine) | state-machine-validator-agent, architect-author-agent | `/implement`, `/audit-roles` |
| **AC-09** (Instructor Analytics) | progress-tracker-agent, generator | `/implement`, `/evaluate` |
| **AC-10** (Admin Console) | generator, architect-author-agent | `/implement`, `/review` |

---

## Agent Configuration

All agent definitions live in `.claude/agents/`:

```
.claude/agents/
├── planner.md
├── generator.md
├── evaluator.md
├── design-critic.md
├── ui-designer.md
├── test-engineer.md
├── security-reviewer.md
├── quiz-grader-agent.md
├── progress-tracker-agent.md
├── course-publisher-agent.md
├── enrollment-manager-agent.md
├── state-machine-validator-agent.md
├── architect-author-agent.md
└── test-engineer-agent.md
```

Each file contains:
- Agent role and responsibility
- Constraints and anti-patterns
- Key files to read
- Acceptance criteria and scoring rubric
- Dependencies on other agents/skills

---

## Agent Lifecycle

### Spawn Phase
```
User runs /command
    ↓
Orchestrator determines agent(s)
    ↓
Agents spawned with:
  - Project manifest
  - Harness architecture.md
  - Relevant specs
  - .claude/ definitions
```

### Work Phase
```
Agent:
  1. Reads project-manifest.json (source of truth)
  2. Reads relevant specs (AC, NFR, business case)
  3. Reads skill definitions
  4. Performs work (code gen, testing, review)
  5. Creates PR or reports findings
```

### Evaluation Phase
```
Evaluator runs sprint contract checks:
  - Tests pass
  - Coverage ≥ 80%
  - AC satisfied (tagged tests)
  - Architecture valid
  - Security scan clean
  ↓
If PASS: PR approved
If FAIL: Design-critic suggests fix → generator retries (max 5)
```

---

## Team Parallelization

When `/implement` is run with multiple stories, generator spawns a team:

```
Generator (orchestrator)
├── quiz-grader-agent (AC-05 implementation)
├── progress-tracker-agent (AC-07 implementation)
├── enrollment-manager-agent (AC-01 implementation)
└── course-publisher-agent (AC-04 implementation)
    
(All agents write tests in parallel, commit to feature branches)
```

Each teammate has its own git branch: `feat/ac-05-quiz`, `feat/ac-01-enrollment`, etc.

After all teammates finish, evaluator merges branches in dependency order.

---

## Coordination & State

Agents coordinate via:

1. **project-manifest.json** — source of truth (immutable during agent work)
2. **claude-progress.txt** — session state, current group, failures
3. **learned-rules.md** — accumulated rules from past failures (ratchet memory)
4. **sprint-contracts/{group-id}.json** — feature group contract (test locations, AC ids)
5. **Git history** — all PRs logged with agent author + review comments

---

## Common Issues & Debugging

| Symptom | Likely Cause | Remedy |
|---------|--------------|--------|
| Agent spawn fails | Missing `.claude/agents/agent-name.md` | Check AGENTS.md, ensure skill/agent registered |
| Sprint contract rejected | Test coverage < 80% | Run `pytest --cov` locally; fix coverage gaps |
| Evaluator timeout | App won't start | Check `/health` endpoint; review init.sh |
| Generator skips a story | Story marked as blocked | Check `claude-progress.txt` for blocked_stories |
| Design-critic loops > 5 times | Design fundamentally flawed | Revisit spec; may need manual intervention |

---

**See `.claude/program.md` for human control knobs to steer agent behavior.**
