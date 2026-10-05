"""UUID newtype aliases for every entity in specs/design/data-models.md.

Using NewType (not plain UUID) makes signatures self-documenting: a function accepting a
LearnerId cannot be called with a CourseId by accident, even though both are UUID at runtime.
"""

from typing import NewType
from uuid import UUID

UserId = NewType("UserId", UUID)
CourseId = NewType("CourseId", UUID)
ModuleId = NewType("ModuleId", UUID)
LessonId = NewType("LessonId", UUID)
QuizId = NewType("QuizId", UUID)
QuestionId = NewType("QuestionId", UUID)
EnrollmentId = NewType("EnrollmentId", UUID)
QuizAttemptId = NewType("QuizAttemptId", UUID)
ProgressSnapshotId = NewType("ProgressSnapshotId", UUID)
LessonCompletionId = NewType("LessonCompletionId", UUID)
AuditLogId = NewType("AuditLogId", UUID)
CorrelationId = NewType("CorrelationId", UUID)
