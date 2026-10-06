import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ApiError } from "../../api/client";
import { getCourse, updateCourseState } from "../../api/coursesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { CourseStateBadge } from "../../components/ui/Badge";
import { Spinner } from "../../components/ui/Spinner";
import { useAuth } from "../../contexts/AuthContext";
import { useAsync } from "../../hooks/useAsync";
import type { CourseState } from "../../types/course";

const PIPELINE: CourseState[] = ["DRAFT", "PUBLISHED", "UNPUBLISHED", "ARCHIVED"];

const ALLOWED_TRANSITIONS: Record<CourseState, CourseState[]> = {
  DRAFT: ["PUBLISHED"],
  PUBLISHED: ["UNPUBLISHED"],
  UNPUBLISHED: ["PUBLISHED", "ARCHIVED"],
  ARCHIVED: [],
};

function canRequestTransition(state: CourseState, target: CourseState, role: string | undefined): boolean {
  if (!ALLOWED_TRANSITIONS[state].includes(target)) return false;
  if (target === "PUBLISHED") return role === "instructor" || role === "admin";
  return role === "admin";
}

export function CourseLifecyclePage() {
  const { courseId } = useParams<{ courseId: string }>();
  const { user } = useAuth();
  const { data: course, error: loadError, loading, reload } = useAsync(
    () => getCourse(courseId ?? ""),
    [courseId],
  );
  const [transitionError, setTransitionError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (loading) return <Spinner label="Loading course..." />;
  if (loadError) return <Alert tone="danger">{loadError}</Alert>;
  if (!course || !courseId) return null;
  const safeCourseId = courseId;

  async function handleTransition(target: CourseState) {
    setTransitionError(null);
    setSubmitting(true);
    try {
      await updateCourseState(safeCourseId, target);
      reload();
    } catch (err) {
      setTransitionError(err instanceof ApiError ? err.message : "Could not update course state.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <Link to="/instructor/courses" className="text-sm text-slate-500">
        My Courses
      </Link>
      <h1 className="mt-1 text-xl font-bold">Course Lifecycle</h1>
      <p className="mb-5 text-sm text-slate-500">{course.title}</p>

      {transitionError && <Alert tone="danger">{transitionError}</Alert>}

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2 text-sm">
          <span>Current state:</span>
          <CourseStateBadge state={course.state} />
        </div>

        <div className="mb-6 flex flex-wrap items-center gap-1.5 text-sm">
          {PIPELINE.map((step, i) => (
            <span key={step} className="flex items-center gap-1.5">
              <span
                className={`rounded-md border px-3 py-1.5 ${
                  step === course.state
                    ? "border-blue-600 font-bold text-blue-600"
                    : "border-slate-300 text-slate-500"
                }`}
              >
                {step}
              </span>
              {i < PIPELINE.length - 1 && <span className="text-slate-400">&rarr;</span>}
            </span>
          ))}
        </div>

        <div className="flex flex-wrap gap-2">
          {PIPELINE.filter((target) => target !== course.state).map((target) => (
            <Button
              key={target}
              variant={target === "UNPUBLISHED" || target === "ARCHIVED" ? "danger" : "secondary"}
              disabled={submitting || !canRequestTransition(course.state, target, user?.role)}
              onClick={() => handleTransition(target)}
            >
              {target === "PUBLISHED" ? "Publish" : target === "DRAFT" ? "Revert to Draft" : target === "UNPUBLISHED" ? "Unpublish" : "Archive"}
            </Button>
          ))}
        </div>
        <p className="mt-3 text-xs text-slate-500">
          Publishing is performed by the owning instructor. Unpublish and Archive require the <strong>admin</strong> role.
        </p>
      </div>
    </div>
  );
}
