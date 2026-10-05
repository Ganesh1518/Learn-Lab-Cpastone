# LearnLab Project Substrate Template

When `/scaffold` is run with the LearnLab profile, Claude must create and populate these substrate artifacts from the interview answers and rubric:

- `docs/business-case.md` — rewritten business context: problem, users, success metrics, rules, value proposition.
- `docs/architecture.md` — architecture diagram, layer boundaries, runtime/deployment topology, and dependency rules.
- `docs/tdd.md` — red-green-refactor workflow and evidence expectations.
- `docs/knowledge-deposits.md` — recurring mistakes converted into durable rules/skills/hooks.
- `docs/fix-loops/README.md` — index of autonomous failure → reproduce → fix → validate → PR traces.
- `docs/evidence/README.md` — index of agent logs, evaluator output, coverage, Playwright snapshots, and PR evidence.
- `specs/app_spec.md` — root spec with AC and NFR references.
- `specs/course-authoring_spec.md`
- `specs/catalog_spec.md`
- `specs/enrollment_spec.md`
- `specs/quiz-engine_spec.md`
- `specs/progress-tracker_spec.md`
- `specs/instructor-workbench_spec.md`
- `AGENTS.md` — table of agent contents only.
- `plugin.json` — project-owned plugin metadata/substrate package.
- `.mcp.json` — Playwright MCP configuration.
- `.gitlab-ci.yml` or selected CI equivalent.

Do not populate these files with fake implementation evidence. They are the contract that Claude Code uses to generate the application.
