#!/usr/bin/env node
'use strict';

// LearnLab project-specific hook: blocks UPDATE/DELETE operations against this project's
// append-only tables (audit_logs, enrollments, lesson_completions, quiz_attempts,
// progress_snapshots) — NFR-02/NFR-05 and the repeated "append-only" lesson in
// docs/knowledge-deposits.md. Repositories for these tables must expose .append()/.create()
// only; this hook catches an UPDATE/DELETE statement sneaking into repository code before
// it reaches a PR, as a second line of defense alongside the DB-level triggers
// (tests/architecture/test_no_mutable_audit_access.py, test_append_only_enrollment_progress.py).

const fs = require('fs');
const path = require('path');

const APPEND_ONLY_TABLES = [
  'audit_logs',
  'enrollments',
  'lesson_completions',
  'quiz_attempts',
  'progress_snapshots',
];

const MUTATION_PATTERNS = [
  // SQLAlchemy Core: update(Model)/delete(Model) where Model's __tablename__ is append-only
  /\b(?:update|delete)\s*\(\s*(\w+)\s*\)/g,
  // Raw-ish SQL strings, just in case
  /\b(UPDATE|DELETE\s+FROM)\s+(\w+)\b/gi,
];

function modelLooksAppendOnly(modelName, content) {
  // Heuristic: does this model's class body declare __tablename__ = "<one of the append-only tables>"?
  const classPattern = new RegExp(`class\\s+${modelName}\\b[\\s\\S]{0,400}?__tablename__\\s*=\\s*["']([\\w]+)["']`);
  const match = content.match(classPattern);
  return match && APPEND_ONLY_TABLES.includes(match[1]);
}

try {
  const input = JSON.parse(fs.readFileSync('/dev/stdin', 'utf8'));
  const filePath = input.tool_input && input.tool_input.file_path;

  if (!filePath || path.extname(filePath).toLowerCase() !== '.py') {
    process.exit(0);
  }
  if (!filePath.includes('/repository/') && !filePath.includes('/migrations/')) {
    process.exit(0);
  }
  if (filePath.includes('/tests/')) {
    process.exit(0);
  }

  let content;
  try {
    content = fs.readFileSync(path.resolve(filePath), 'utf8');
  } catch (_) {
    process.exit(0);
  }

  const findings = [];

  // Raw SQL / migration check: any UPDATE or DELETE FROM mentioning an append-only table name.
  for (const table of APPEND_ONLY_TABLES) {
    const sqlPattern = new RegExp(`\\b(UPDATE\\s+${table}|DELETE\\s+FROM\\s+${table})\\b`, 'gi');
    if (sqlPattern.test(content)) {
      findings.push(`raw SQL UPDATE/DELETE against append-only table "${table}"`);
    }
  }

  // SQLAlchemy Core check: update(Model)/delete(Model) where Model maps to an append-only table.
  const coreCallPattern = /\b(?:update|delete)\s*\(\s*(\w+)\s*\)/g;
  let m;
  while ((m = coreCallPattern.exec(content)) !== null) {
    if (modelLooksAppendOnly(m[1], content)) {
      findings.push(`update()/delete() called against append-only model "${m[1]}"`);
    }
  }

  if (findings.length > 0) {
    const out = [`BLOCKED: Append-only table mutation detected in ${filePath}:`];
    for (const f of findings) out.push(`  - ${f}`);
    out.push(
      'Fix: append-only tables (' +
        APPEND_ONLY_TABLES.join(', ') +
        ') must only ever be INSERTed into. See docs/knowledge-deposits.md "Append-Only Audit Trail" and NFR-02/NFR-05.',
    );
    process.stdout.write(out.join('\n') + '\n');
    process.exit(2);
  }
} catch (_) {
  // Silent exit — stderr output triggers "hook error" in Claude Code
}

process.exit(0);
