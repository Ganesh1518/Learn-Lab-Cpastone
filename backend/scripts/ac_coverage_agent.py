"""Programmatic Claude Agent SDK usage: an autonomous AC-coverage auditor.

Unlike `.claude/commands/check-ac.md` (a slash command a human or Claude Code session runs
interactively), this script drives the Claude Agent SDK directly and non-interactively — e.g.
from CI, from a cron job, or from any Python process that isn't itself a Claude Code session.
It asks an agent to grep the repo for every AC-01..AC-10 / NFR-01..NFR-08 tag, cross-check
against specs/app_spec.md's claimed test locations, and write a machine-readable report.

Usage:
    ANTHROPIC_API_KEY=... uv run python scripts/ac_coverage_agent.py

Requires the `claude-agent-sdk` package (see pyproject.toml's dev dependencies) and a real
ANTHROPIC_API_KEY — this is not runnable without API credentials, by design: it demonstrates
real programmatic SDK usage, not a mocked example.
"""

import asyncio
import json
import sys
from pathlib import Path

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query

REPO_ROOT = Path(__file__).resolve().parents[2]

PROMPT = """\
You are auditing acceptance-criteria test coverage for the LearnLab project.

1. Read specs/app_spec.md and list every AC-01 through AC-10 and NFR-01 through NFR-08,
   noting each one's claimed "Test Location".
2. For each id, grep backend/tests/ and e2e/ for that id (both "AC-01" and "test_ac_01" forms).
3. For each id, report whether at least one matching test file/function actually exists on
   disk at (or near) the claimed Test Location, or elsewhere in the repo.
4. Output ONLY a JSON object (no prose, no markdown fences) with this exact shape:
   {"results": [{"id": "AC-01", "covered": true,
   "evidence": "backend/tests/integration/test_enrollment.py::test_ac_01_..."}, ...]}

Do not modify any files. This is a read-only audit.
"""


async def run_audit() -> dict:
    options = ClaudeAgentOptions(
        cwd=str(REPO_ROOT),
        allowed_tools=["Read", "Grep", "Glob"],
        permission_mode="plan",  # read-only: no edits, no bash side effects
    )

    final_text = ""
    async for message in query(prompt=PROMPT, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    final_text += block.text
        elif isinstance(message, ResultMessage):
            if message.is_error:
                raise RuntimeError(f"Agent run failed: {message.result}")

    return json.loads(final_text)


def main() -> int:
    try:
        report = asyncio.run(run_audit())
    except Exception as exc:  # noqa: BLE001 - CLI entrypoint, want a clean error message
        print(f"AC coverage audit failed: {exc}", file=sys.stderr)
        return 1

    uncovered = [r for r in report.get("results", []) if not r.get("covered")]
    for r in report.get("results", []):
        status = "PASS" if r.get("covered") else "FAIL"
        print(f"[{status}] {r.get('id')}: {r.get('evidence', '(no evidence found)')}")

    if uncovered:
        print(f"\n{len(uncovered)} id(s) have no detected test coverage.", file=sys.stderr)
        return 1

    print("\nAll AC/NFR ids have detected test coverage.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
