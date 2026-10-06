#!/usr/bin/env node
'use strict';

// LearnLab project-specific hook: blocks a new FastAPI route handler in src/api/routers/ that
// has no apparent auth/role dependency — NFR-04: "Auth enforced at controller layer;
// learner/instructor/admin roles separated." This is a heuristic guard against the easiest
// mistake to make (a new route with a plain `db: DbSession` param and nothing establishing
// who the caller is), not a substitute for tests/architecture/test_ownership_boundaries.py,
// which actually asserts the shape of AuthorizationService's methods.

const fs = require('fs');
const path = require('path');

const AUTH_PARAM_PATTERN = /\b(?:CurrentUser|AdminUser|OptionalUser|actor\s*:\s*AuthenticatedActor)\b/;
const ROUTE_DECORATOR_PATTERN = /@router\.(get|post|patch|put|delete)\s*\(/g;

try {
  const input = JSON.parse(fs.readFileSync('/dev/stdin', 'utf8'));
  const filePath = input.tool_input && input.tool_input.file_path;

  if (!filePath || path.extname(filePath).toLowerCase() !== '.py') {
    process.exit(0);
  }
  if (!filePath.includes('/api/routers/')) {
    process.exit(0);
  }
  // The health-check endpoint is intentionally unauthenticated.
  if (filePath.includes('health_router.py')) {
    process.exit(0);
  }

  let content;
  try {
    content = fs.readFileSync(path.resolve(filePath), 'utf8');
  } catch (_) {
    process.exit(0);
  }

  // Split into per-route-handler chunks: from one @router.<verb> decorator to the next
  // (or EOF), and check each chunk's handler signature for an auth-bearing parameter.
  const decoratorIndices = [];
  let m;
  const re = new RegExp(ROUTE_DECORATOR_PATTERN);
  while ((m = re.exec(content)) !== null) {
    decoratorIndices.push(m.index);
  }

  const findings = [];
  for (let i = 0; i < decoratorIndices.length; i++) {
    const start = decoratorIndices[i];
    const end = i + 1 < decoratorIndices.length ? decoratorIndices[i + 1] : content.length;
    const chunk = content.slice(start, end);

    // Grab just the function signature (up to the first colon-newline at base indentation),
    // which is enough to see the parameter list.
    const sigMatch = chunk.match(/async\s+def\s+(\w+)\s*\(([\s\S]*?)\)\s*(?:->|:)/);
    if (!sigMatch) continue;

    const [, handlerName, params] = sigMatch;
    if (!AUTH_PARAM_PATTERN.test(params)) {
      findings.push(handlerName);
    }
  }

  if (findings.length > 0) {
    const out = [
      `BLOCKED: ${filePath} has route handler(s) with no auth dependency in their signature:`,
      ...findings.map((f) => `  - ${f}`),
      '  Fix: add a CurrentUser / AdminUser / OptionalUser (or actor: AuthenticatedActor) parameter,',
      '  then re-check the role with AuthorizationService inside the handler/service (defense in depth).',
      '  See NFR-04 in specs/app_spec.md and tests/architecture/test_ownership_boundaries.py.',
    ];
    process.stdout.write(out.join('\n') + '\n');
    process.exit(2);
  }
} catch (_) {
  // Silent exit — stderr output triggers "hook error" in Claude Code
}

process.exit(0);
