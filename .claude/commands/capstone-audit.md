---
name: capstone-audit
description: Audit the current repository against the LearnLab BC-AINE-011 AI-Native Engineer Capstone rubric.
---

# /capstone-audit — LearnLab Rubric Audit

Use `.claude/templates/learnlab-capstone-requirements.md` as the rubric source of truth.

Do not modify application code during the audit unless the user explicitly asks for a remediation pass.

Produce a checklist covering:

1. Working application and seeded dummy data.
2. `docs/business-case.md`.
3. `specs/app_spec.md` and all required feature specs.
4. Layered CLAUDE.md hierarchy and `AGENTS.md`.
5. At least 2 project skills, commands, hooks, and agents.
6. Programmatic Claude Agent SDK usage under `scripts/`.
7. Project `plugin.json`.
8. `.mcp.json` with Playwright MCP and evidence of evaluator use.
9. AC-01 through AC-10 and a test reference for every AC.
10. NFR-01 through NFR-08.
11. At least 4 domain rule/policy/validator files.
12. Architecture documentation and at least 3 structural architecture tests.
13. TDD evidence and at least 10 test files across history.
14. 3,000+ lines of meaningful generated code.
15. At least 20 unit tests and a coverage artifact.
16. Playwright UI tests and snapshot evidence.
17. CI build/test pipeline and Claude Code Action/equivalent.
18. At least 3 PR-driven merges and zero direct commits to main.
19. Autonomous fix-loop evidence.
20. Knowledge-deposit log.
21. Multiple sprint evidence.

For every item report: PASS / PARTIAL / FAIL, evidence path(s), and the next action. Never mark an item PASS based only on an expected file name; inspect the content and, where relevant, Git history or test output.

Finish with:
- mandatory score-risk summary,
- missing artifacts,
- highest-value remediation order,
- exact commands the next Claude session should run.
