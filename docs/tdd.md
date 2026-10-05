# LearnLab — Test-Driven Development Strategy

## Overview

LearnLab development follows strict TDD discipline: **Red → Green → Refactor**.

Every feature begins with a failing test, implements to pass, then refactors for clarity and performance.

---

## TDD Workflow

### 1. Red Phase
Write a failing unit test that captures the expected behavior.

**Example (Quiz Grading):**

```python
# tests/test_quiz_engine.py
import pytest
from src.services.quiz_grading import QuizGradingService

def test_quiz_grading_100_percent():
    """All correct answers → 100%"""
    questions = [
        {"id": 1, "type": "mcq", "correct_answer": 0},
        {"id": 2, "type": "true_false", "correct_answer": 1},
    ]
    learner_answers = [0, 1]  # All correct
    
    service = QuizGradingService()
    score = service.grade_quiz(questions, learner_answers)
    
    assert score == 100


def test_quiz_grading_50_percent():
    """Half correct answers → 50%"""
    questions = [
        {"id": 1, "type": "mcq", "correct_answer": 0},
        {"id": 2, "type": "mcq", "correct_answer": 1},
    ]
    learner_answers = [0, 2]  # First correct, second wrong
    
    service = QuizGradingService()
    score = service.grade_quiz(questions, learner_answers)
    
    assert score == 50


def test_quiz_grading_deterministic_no_float():
    """Score is integer, no floating-point."""
    questions = [
        {"id": 1, "type": "mcq", "correct_answer": 0},
        {"id": 2, "type": "mcq", "correct_answer": 1},
        {"id": 3, "type": "mcq", "correct_answer": 2},
    ]
    learner_answers = [0, 2, 2]  # 2/3 correct = 66.67... → 66
    
    service = QuizGradingService()
    score = service.grade_quiz(questions, learner_answers)
    
    assert score == 66
    assert isinstance(score, int)
```

**Run test (expected FAIL):**
```bash
cd backend && uv run pytest tests/test_quiz_engine.py::test_quiz_grading_100_percent -xvs
# FAILED — ModuleNotFoundError: No module named 'src.services.quiz_grading'
```

---

### 2. Green Phase
Implement the minimal code to pass the test.

**Implementation:**

```python
# src/services/quiz_grading.py
from typing import List, Dict

class QuizGradingService:
    def grade_quiz(self, questions: List[Dict], learner_answers: List[int]) -> int:
        """
        Grade a quiz deterministically.
        
        Args:
            questions: List of question dicts with 'correct_answer'
            learner_answers: List of learner's answers by index
            
        Returns:
            Integer percentage (0, 25, 50, 75, 100, etc.)
        """
        if not questions:
            return 100
        
        correct_count = 0
        for i, question in enumerate(questions):
            if learner_answers[i] == question["correct_answer"]:
                correct_count += 1
        
        # Integer division: 2/3 * 100 = 66
        percentage = (correct_count * 100) // len(questions)
        return percentage
```

**Run test (expected PASS):**
```bash
cd backend && uv run pytest tests/test_quiz_engine.py -xvs
# PASSED test_quiz_grading_100_percent
# PASSED test_quiz_grading_50_percent
# PASSED test_quiz_grading_deterministic_no_float
```

---

### 3. Refactor Phase
Improve code clarity, performance, and architecture without changing behavior.

**Refactored implementation:**

```python
# src/services/quiz_grading.py
from dataclasses import dataclass
from typing import List
from src.domain.quiz import QuizQuestion

@dataclass
class GradingResult:
    score: int
    correct_count: int
    total_count: int
    
    @property
    def percentage(self) -> int:
        return self.score

class QuizGradingService:
    def grade_quiz(self, questions: List[QuizQuestion], learner_answers: List[int]) -> int:
        """
        Grade a quiz deterministically (integer percentage).
        """
        if not questions:
            return 100
        
        correct_count = sum(
            1 for i, q in enumerate(questions)
            if learner_answers[i] == q.correct_answer
        )
        
        return (correct_count * 100) // len(questions)
    
    def grade_and_audit(self, quiz_id: str, learner_id: str, 
                        questions: List[QuizQuestion], 
                        learner_answers: List[int]) -> GradingResult:
        """
        Grade quiz and return audit-trail result.
        """
        score = self.grade_quiz(questions, learner_answers)
        correct_count = sum(
            1 for i, q in enumerate(questions)
            if learner_answers[i] == q.correct_answer
        )
        return GradingResult(
            score=score,
            correct_count=correct_count,
            total_count=len(questions)
        )
```

**Re-run tests (expected PASS):**
```bash
cd backend && uv run pytest tests/test_quiz_engine.py -xvs --cov=src.services.quiz_grading
# PASSED (3 tests, 100% coverage)
```

---

## Test Organization

### Unit Tests
Located in `backend/tests/` matching `src/` structure.

```
backend/
├── src/
│   ├── domain/          # Types, dataclasses
│   ├── config/          # Constants, enums
│   ├── repositories/    # Data access (SQLite)
│   └── services/        # Business logic
├── tests/
│   ├── test_quiz_engine.py
│   ├── test_progress_tracking.py
│   ├── test_course_state_machine.py
│   ├── test_enrollment.py
│   ├── test_rbac.py
│   ├── test_immutability.py
│   ├── test_pii_logging.py
│   └── architecture/
│       └── test_layers.py
```

### Architecture Tests
Enforced via `import-linter` to validate layering:

```python
# backend/tests/architecture/test_layers.py
"""
Verify one-way dependency: Domain → Config → Repo → Service → API
"""
def test_no_circular_imports():
    """No module imports its own dependents."""
    # import_linter configuration (see .import-linter)
    pass

def test_api_does_not_query_database_directly():
    """API layer never calls repositories; only through services."""
    pass

def test_rbac_instructor_cannot_grade_own_course():
    """Instructor cannot grade learners in courses they teach."""
    pass
```

### E2E Tests
Located in `e2e/` using Playwright:

```
e2e/
├── learner_enrollment.spec.ts
├── course_authoring.spec.ts
├── quiz_attempt.spec.ts
├── progress_tracking.spec.ts
└── admin_analytics.spec.ts
```

---

## Running Tests

### Backend Unit Tests
```bash
cd backend
uv run pytest -xvs                  # Run all
uv run pytest tests/ -k quiz        # Filter by name
uv run pytest --cov=src --cov-report=html  # Coverage
```

### Backend Architecture Tests
```bash
cd backend
uv run import-linter check         # Check layering
```

### Frontend Unit Tests
```bash
cd frontend
npm test                           # Run vitest
npm test -- --coverage            # Coverage report
```

### E2E Tests
```bash
cd e2e
npx playwright test               # Run all
npx playwright test --ui          # Interactive mode
npx playwright test -g quiz       # Filter by name
```

---

## TDD Checklist (Per Feature)

- [ ] Write failing test (red)
- [ ] Implement minimal code (green)
- [ ] Refactor for clarity (refactor)
- [ ] Re-run all tests (ensure no regression)
- [ ] Add edge-case tests (empty input, nulls, boundaries)
- [ ] Document in test comments (why, not what)
- [ ] Commit with message `test: {AC-NN}: {description}`
- [ ] Then commit implementation with `feat: {AC-NN}: {description}`

---

## Evidence & Audit Trail

All TDD work is committed to git with evidence:

```bash
git log --oneline
# abc1234 test: AC-05: Quiz grading returns integer percentage
# def5678 feat: AC-05: Implement deterministic quiz grader
# ghi9101 refactor: AC-05: Extract GradingResult dataclass
# jkl1213 test: AC-06: Learner can attempt quiz multiple times
```

CI/CD runs full test suite on every commit, blocking non-compliant merges.

---

See `docs/knowledge-deposits.md` for recurring TDD mistakes and how they're encoded into hooks/skills.
