import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { ApiError } from "../../api/client";
import { getCourse } from "../../api/coursesApi";
import { createEnrollment } from "../../api/enrollmentsApi";
import { listLessons, listModules } from "../../api/modulesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Spinner } from "../../components/ui/Spinner";
import { useAuth } from "../../contexts/AuthContext";
import { getLessonQuizId } from "../../lib/lessonQuizzes";
import { getEnrollments, recordEnrollment } from "../../lib/learnerEnrollments";
import type { Course, Lesson, Module } from "../../types/course";

export function CourseDetailPage() {
  const { courseId } = useParams<{ courseId: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [course, setCourse] = useState<Course | null>(null);
  const [contents, setContents] = useState<Array<{ module: Module; lessons: Lesson[] }>>([]);
  const [enrolled, setEnrolled] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!courseId) return;
    void getCourse(courseId).then(async (c) => {
      setCourse(c);
      const { items: modules } = await listModules(courseId);
      const withLessons = await Promise.all(
        modules.map(async (module) => ({
          module,
          lessons: (await listLessons(courseId, module.module_id)).items,
        })),
      );
      setContents(withLessons);
    });
    if (user?.role === "learner") {
      setEnrolled(getEnrollments(user.userId).some((e) => e.courseId === courseId));
    }
  }, [courseId, user]);

  async function handleEnroll() {
    if (!courseId || !course || !user) return;
    setError(null);
    setSubmitting(true);
    try {
      const enrollment = await createEnrollment(courseId);
      recordEnrollment(user.userId, {
        enrollmentId: enrollment.enrollment_id,
        courseId,
        courseTitle: course.title,
        enrolledAt: enrollment.enrolled_at,
      });
      setEnrolled(true);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
        if (err.code === "DUPLICATE_ENROLLMENT") setEnrolled(true);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (!course) return <Spinner label="Loading course..." />;

  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/catalog" className="text-sm text-slate-500">
        Catalog
      </Link>

      <section className="mb-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-2.5 flex gap-1.5">
          <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-500">
            {course.category}
          </span>
          <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-500">
            {course.difficulty}
          </span>
        </div>
        <h1 className="mb-2 text-2xl font-bold">{course.title}</h1>
        <p className="mb-4 text-sm text-slate-500">{course.description}</p>

        <div className="flex items-center gap-3.5">
          {enrolled ? (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-green-100 px-3.5 py-1.5 text-sm font-semibold text-green-700">
              &#10003; Enrolled
            </span>
          ) : user?.role === "learner" ? (
            <Button onClick={handleEnroll} disabled={submitting || course.state !== "PUBLISHED"}>
              Enroll in this course
            </Button>
          ) : !user ? (
            <Button onClick={() => navigate("/login")}>Log in to enroll</Button>
          ) : null}
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
      </section>

      <section aria-label="Course contents" className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {contents.map(({ module, lessons }) => (
          <div key={module.module_id} className="border-b border-slate-200 last:border-b-0">
            <div className="bg-slate-50 px-5 py-3.5 text-sm font-semibold">
              {module.order}. {module.title}
            </div>
            {lessons.map((lesson) => {
              const quizId = getLessonQuizId(lesson.lesson_id);
              return (
                <div
                  key={lesson.lesson_id}
                  className="flex items-center justify-between border-t border-slate-100 px-5 py-2.5 pl-8 text-sm text-slate-500"
                >
                  <span>
                    {lesson.order}. {lesson.title}
                  </span>
                  {quizId && enrolled && (
                    <Link to={`/quizzes/${quizId}`} className="rounded-md bg-blue-100 px-2 py-0.5 text-xs font-semibold text-blue-700">
                      Take quiz
                    </Link>
                  )}
                </div>
              );
            })}
          </div>
        ))}
      </section>
    </div>
  );
}
