import { useEffect, useState } from "react";

import { listLessons, listModules } from "../../api/modulesApi";
import { getProgress } from "../../api/enrollmentsApi";
import { EmptyState } from "../../components/ui/EmptyState";
import { Spinner } from "../../components/ui/Spinner";
import { useAuth } from "../../contexts/AuthContext";
import { getEnrollments } from "../../lib/learnerEnrollments";
import type { Lesson } from "../../types/course";
import { EnrolledCourseCard, type EnrolledCourse } from "./EnrolledCourseCard";

export function MyCoursesPage() {
  const { user } = useAuth();
  const [courses, setCourses] = useState<EnrolledCourse[] | null>(null);

  useEffect(() => {
    if (!user) return;
    void loadCourses(user.userId).then(setCourses);
  }, [user]);

  async function loadCourses(userId: string): Promise<EnrolledCourse[]> {
    const enrollments = getEnrollments(userId);
    return Promise.all(
      enrollments.map(async (enrollment) => {
        const progress = await getProgress(enrollment.enrollmentId);
        const lessons = await fetchAllLessons(enrollment.courseId);
        return {
          enrollment_id: enrollment.enrollmentId,
          course_title: enrollment.courseTitle,
          enrolled_at: enrollment.enrolledAt,
          progress,
          lessons,
          completedLessonIds: new Set<string>(),
        };
      }),
    );
  }

  async function fetchAllLessons(courseId: string): Promise<Lesson[]> {
    const { items: modules } = await listModules(courseId);
    const perModule = await Promise.all(modules.map((m) => listLessons(courseId, m.module_id)));
    return perModule.flatMap((res) => res.items);
  }

  return (
    <div>
      <h1 className="text-2xl font-bold">My Courses</h1>
      <p className="mb-5 text-sm text-slate-500">Track your progress across enrolled courses.</p>

      {courses === null && <Spinner label="Loading your courses..." />}

      {courses !== null && courses.length === 0 && (
        <EmptyState title="You're not enrolled in any courses yet">
          <p>Browse the catalog to find a course and enroll.</p>
        </EmptyState>
      )}

      {courses !== null && courses.length > 0 && (
        <div className="grid grid-cols-[repeat(auto-fill,minmax(320px,1fr))] gap-4">
          {courses.map((course) => (
            <EnrolledCourseCard key={course.enrollment_id} course={course} />
          ))}
        </div>
      )}
    </div>
  );
}
