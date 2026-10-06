#!/usr/bin/env node
'use strict';

// LearnLab project-specific hook: blocks a new Alembic migration from shipping a populated
// downgrade() function — NFR-05: "Database migrations are append-only." A rollback migration
// is exactly the kind of destructive-by-design operation this capstone's domain rules forbid.
// An empty `def downgrade(): pass` (or `...`) is fine; anything else is blocked.

const fs = require('fs');
const path = require('path');

try {
  const input = JSON.parse(fs.readFileSync('/dev/stdin', 'utf8'));
  const filePath = input.tool_input && input.tool_input.file_path;

  if (!filePath) {
    process.exit(0);
  }
  const normalised = filePath.replace(/\\/g, '/');
  if (!normalised.includes('/migrations/versions/') || path.extname(filePath) !== '.py') {
    process.exit(0);
  }

  let content;
  try {
    content = fs.readFileSync(path.resolve(filePath), 'utf8');
  } catch (_) {
    process.exit(0);
  }

  const defMatch = content.match(/def\s+downgrade\s*\([^)]*\)\s*(?:->\s*\w+\s*)?:\s*\n/);
  if (!defMatch) {
    process.exit(0);
  }

  const bodyStart = defMatch.index + defMatch[0].length;
  const rest = content.slice(bodyStart);
  // The body runs until the next top-level (column-0) "def " or end of file.
  const nextDefMatch = rest.match(/\ndef\s/);
  const body = (nextDefMatch ? rest.slice(0, nextDefMatch.index) : rest)
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l.length > 0 && !l.startsWith('#'));

  const isEffectivelyEmpty = body.every((l) => l === 'pass' || l === '...');

  if (!isEffectivelyEmpty) {
    const out = [
      `BLOCKED: ${filePath} has a non-empty downgrade() — migrations must be append-only (NFR-05).`,
      '  Found downgrade() body:',
      ...body.map((l) => `    ${l}`),
      '  Fix: downgrade() must be `pass` (or omitted entirely). No rollback migrations in this project.',
      '  See docs/knowledge-deposits.md "Database Migration Append-Only".',
    ];
    process.stdout.write(out.join('\n') + '\n');
    process.exit(2);
  }
} catch (_) {
  // Silent exit — stderr output triggers "hook error" in Claude Code
}

process.exit(0);
