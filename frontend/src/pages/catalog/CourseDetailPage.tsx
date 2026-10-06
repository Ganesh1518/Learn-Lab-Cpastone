import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { ApiError } from "../../api/client";
import { getCourse } from "../../api/coursesApi";
import { createEnrollment } from "../../api/enrollmentsApi";
import { listLearnerProgress } from "../../api/learnersApi";
import { listLessons, listModules } from "../../api/modulesApi";
import { getQuizByLesson } from "../../api/quizzesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Spinner } from "../../components/ui/Spinner";
import { useAuth } from "../../contexts/AuthContext";
import { useAsync } from "../../hooks/useAsync";
import type { Course, Lesson, Module } from "../../types/course";

interface LessonWithQuiz {
  lesson: Lesson;
  quizId: string | null;
}

interface CourseDetail {
  course: Course;
  contents: Array<{ module: Module; lessons: LessonWithQuiz[] }>;
  enrolled: boolean;
}

async function loadCourseDetail(
  courseId: string,
  learnerUserId: string | undefined,
): Promise<CourseDetail> {
  const course = await getCourse(courseId);
  const { items: modules } = await listModules(courseId);
  const contents = await Promise.all(
    modules.map(async (module) => {
      const { items: lessons } = await listLessons(courseId, module.module_id);
      const withQuiz = await Promise.all(
        lessons.map(async (lesson) => ({
          lesson,
          quizId: await getQuizByLesson(lesson.lesson_id)
            .then((quiz) => quiz.quiz_id)
            .catch(() => null),
        })),
      );
      return { module, lessons: withQuiz };
    }),
  );

  let enrolled = false;
  if (learnerUserId) {
    const { items } = await listLearnerProgress(learnerUserId);
    enrolled = items.some((item) => item.course_id === courseId);
  }

  return { course, contents, enrolled };
}

export function CourseDetailPage() {
  const { courseId } = useParams<{ courseId: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [enrollError, setEnrollError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const learnerUserId = user?.role === "learner" ? user.userId : undefined;
  const { data, error, loading, reload } = useAsync(
    () => loadCourseDetail(courseId ?? "", learnerUserId),
    [courseId, learnerUserId],
  );

  async function handleEnroll() {
    if (!courseId || !user) return;
    setEnrollError(null);
    setSubmitting(true);
    try {
      await createEnrollment(courseId);
      reload();
    } catch (err) {
      if (err instanceof ApiError) setEnrollError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Spinner label="Loading course..." />;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!data) return null;

  const { course, contents, enrolled } = data;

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
        {enrollError && <Alert tone="danger">{enrollError}</Alert>}
      </section>

      <section aria-label="Course contents" className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {contents.map(({ module, lessons }) => (
          <div key={module.module_id} className="border-b border-slate-200 last:border-b-0">
            <div className="bg-slate-50 px-5 py-3.5 text-sm font-semibold">
              {module.order}. {module.title}
            </div>
            {lessons.map(({ lesson, quizId }) => (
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
            ))}
          </div>
        ))}
      </section>
    </div>
  );
}
