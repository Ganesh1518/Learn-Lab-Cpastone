#!/usr/bin/env node
'use strict';

// LearnLab project-specific hook: blocks code outside course_state_service.py from directly
// assigning Course.state — AC-08: the DRAFT->PUBLISHED->UNPUBLISHED->ARCHIVED state machine
// must be the only path that mutates a course's state, so transition validation
// (module/lesson-count checks, role checks) can never be bypassed by a shortcut write
// elsewhere (e.g. a router or an unrelated service directly doing `course.state = ...`).

const fs = require('fs');
const path = require('path');

const DIRECT_ASSIGNMENT_PATTERN = /\b\w*course\w*\.state\s*=(?!=)/i;
const OWNING_FILE = 'course_state_service.py';

try {
  const input = JSON.parse(fs.readFileSync('/dev/stdin', 'utf8'));
  const filePath = input.tool_input && input.tool_input.file_path;

  if (!filePath || path.extname(filePath).toLowerCase() !== '.py') {
    process.exit(0);
  }
  if (path.basename(filePath) === OWNING_FILE) {
    process.exit(0);
  }
  if (filePath.includes('/tests/') || filePath.includes('/migrations/')) {
    process.exit(0);
  }
  // Only relevant to application source, not the repository/ORM layer itself (the
  // repository's update_state() method is the one legitimate low-level writer, called
  // only by course_state_service.py).
  if (!filePath.includes('/service/') && !filePath.includes('/api/')) {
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
    if (DIRECT_ASSIGNMENT_PATTERN.test(lines[i])) {
      findings.push({ lineNumber: i + 1, text: lines[i].trim() });
    }
  }

  if (findings.length > 0) {
    const out = [
      `BLOCKED: ${filePath} assigns course.state directly, bypassing the state machine (AC-08):`,
    ];
    for (const { lineNumber, text } of findings) out.push(`  line ${lineNumber}: ${text}`);
    out.push(
      '  Fix: route all course-state changes through CourseStateService, which enforces valid',
      '  transitions, the module/lesson-count publish guard, and the owner/admin role split.',
      '  See docs/architecture.md and specs/course-authoring_spec.md.',
    );
    process.stdout.write(out.join('\n') + '\n');
    process.exit(2);
  }
} catch (_) {
  // Silent exit — stderr output triggers "hook error" in Claude Code
}

process.exit(0);
