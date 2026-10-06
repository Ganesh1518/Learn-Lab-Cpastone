import { getProgress } from "../../api/enrollmentsApi";
import { listLearnerProgress } from "../../api/learnersApi";
import { listLessons, listModules } from "../../api/modulesApi";
import { Alert } from "../../components/ui/Alert";
import { EmptyState } from "../../components/ui/EmptyState";
import { Spinner } from "../../components/ui/Spinner";
import { useAuth } from "../../contexts/AuthContext";
import { useAsync } from "../../hooks/useAsync";
import type { Lesson } from "../../types/course";
import { EnrolledCourseCard, type EnrolledCourse } from "./EnrolledCourseCard";

async function fetchAllLessons(courseId: string): Promise<Lesson[]> {
  const { items: modules } = await listModules(courseId);
  const perModule = await Promise.all(modules.map((m) => listLessons(courseId, m.module_id)));
  return perModule.flatMap((res) => res.items);
}

async function loadMyCourses(learnerUserId: string): Promise<EnrolledCourse[]> {
  const { items: enrollments } = await listLearnerProgress(learnerUserId);
  return Promise.all(
    enrollments.map(async (enrollment) => {
      const progress = await getProgress(enrollment.enrollment_id);
      const lessons = await fetchAllLessons(enrollment.course_id);
      return {
        enrollment_id: enrollment.enrollment_id,
        course_title: enrollment.course_title,
        progress,
        lessons,
        completedLessonIds: new Set<string>(),
      };
    }),
  );
}

export function MyCoursesPage() {
  const { user } = useAuth();
  const { data: courses, error, loading } = useAsync(
    () => loadMyCourses(user?.userId ?? ""),
    [user?.userId],
  );

  return (
    <div>
      <h1 className="text-2xl font-bold">My Courses</h1>
      <p className="mb-5 text-sm text-slate-500">Track your progress across enrolled courses.</p>

      {loading && <Spinner label="Loading your courses..." />}
      {error && <Alert tone="danger">{error}</Alert>}

      {courses && courses.length === 0 && (
        <EmptyState title="You're not enrolled in any courses yet">
          <p>Browse the catalog to find a course and enroll.</p>
        </EmptyState>
      )}

      {courses && courses.length > 0 && (
        <div className="grid grid-cols-[repeat(auto-fill,minmax(320px,1fr))] gap-4">
          {courses.map((course) => (
            <EnrolledCourseCard key={course.enrollment_id} course={course} />
          ))}
        </div>
      )}
    </div>
  );
}
