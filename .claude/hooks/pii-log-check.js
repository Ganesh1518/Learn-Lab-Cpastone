#!/usr/bin/env node
'use strict';

// LearnLab project-specific hook: blocks logging/print statements that interpolate a known
// PII-bearing attribute (email, name, phone) in plaintext — NFR-03: "Learner PII never
// written to logs in plaintext." See docs/knowledge-deposits.md "PII in Logs".
//
// This is a heuristic, not a type-checker: it flags the common mistake (f-string/concat
// logging of `.email`/`.name`/`.password` on a user/learner-shaped object), not every
// possible PII leak. Logging an opaque id (`user.id`, `learner_id`) is fine and not flagged.

const fs = require('fs');
const path = require('path');

const PII_ATTR_PATTERN = /\b(?:learner|user|instructor|admin)\.(?:email|name|phone|password|password_hash)\b/;
const LOG_CALL_PATTERN = /(?:logger\.\w+|logging\.\w+|print)\s*\(/;

try {
  const input = JSON.parse(fs.readFileSync('/dev/stdin', 'utf8'));
  const filePath = input.tool_input && input.tool_input.file_path;

  if (!filePath) {
    process.exit(0);
  }

  const ext = path.extname(filePath).toLowerCase();
  if (ext !== '.py') {
    process.exit(0);
  }

  // Tests intentionally construct/assert against PII fields; only gate application source.
  if (filePath.includes('/tests/') || filePath.includes('/migrations/')) {
    process.exit(0);
  }

  let content;
  try {
    content = fs.readFileSync(path.resolve(filePath), 'utf8');
  } catch (_) {
    process.exit(0);
  }

  const lines = content.split('\n');
  const findings = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (LOG_CALL_PATTERN.test(line) && PII_ATTR_PATTERN.test(line)) {
      findings.push({ lineNumber: i + 1, text: line.trim() });
    }
  }

  if (findings.length > 0) {
    const out = [`BLOCKED: Possible PII logged in plaintext in ${filePath}:`];
    for (const { lineNumber, text } of findings) {
      out.push(`  line ${lineNumber}: ${text}`);
    }
    out.push(
      'Fix: log an opaque id (user.id / learner_id) instead of email/name/phone. ' +
        'See docs/knowledge-deposits.md "PII in Logs" and NFR-03 in specs/app_spec.md.',
    );
    process.stdout.write(out.join('\n') + '\n');
    process.exit(2);
  }
} catch (_) {
  // Silent exit — stderr output triggers "hook error" in Claude Code
}

process.exit(0);
