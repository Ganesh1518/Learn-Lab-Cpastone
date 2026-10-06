import { useEffect, useState } from "react";

import { getCourse, getCourseAnalytics, getCourseLearners } from "../../api/coursesApi";
import { EmptyState } from "../../components/ui/EmptyState";
import { ProgressBandBadge } from "../../components/ui/Badge";
import { Spinner } from "../../components/ui/Spinner";
import { getCreatedCourseIds } from "../../lib/instructorCourses";
import { useAuth } from "../../contexts/AuthContext";
import type { CourseAnalyticsResponse, LearnerProgressItem } from "../../types/course";
import { BandBars } from "./BandBars";

interface CourseAnalytics {
  courseId: string;
  courseTitle: string;
  analytics: CourseAnalyticsResponse;
  learners: LearnerProgressItem[];
}

export function InstructorAnalyticsView() {
  const { user } = useAuth();
  const [courses, setCourses] = useState<CourseAnalytics[] | null>(null);

  useEffect(() => {
    if (!user) return;
    void loadAnalytics(user.userId).then(setCourses);
  }, [user]);

  async function loadAnalytics(userId: string): Promise<CourseAnalytics[]> {
    const ids = getCreatedCourseIds(userId);
    const results = await Promise.all(
      ids.map(async (courseId) => {
        const course = await getCourse(courseId);
        const analytics = await getCourseAnalytics(courseId);
        const { items: learners } = await getCourseLearners(courseId);
        return { courseId, courseTitle: course.title, analytics, learners };
      }),
    );
    return results;
  }

  if (courses === null) return <Spinner label="Loading analytics..." />;
  if (courses.length === 0) {
    return <EmptyState title="No courses yet">Create and publish a course to see analytics.</EmptyState>;
  }

  return (
    <div>
      {courses.map((course) => (
        <div key={course.courseId} className="mb-8">
          <h2 className="mb-3 text-base font-semibold">{course.courseTitle}</h2>
          <div className="mb-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-3 text-sm font-semibold">Learners by progress band</h3>
            <BandBars counts={course.analytics.learner_count_by_band} />
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-3 text-sm font-semibold">Enrolled learners</h3>
            {course.learners.length === 0 ? (
              <p className="text-sm text-slate-500">No learners enrolled yet.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b-2 border-slate-200 text-left text-slate-500">
                    <th className="py-2.5">Name</th>
                    <th className="py-2.5">Enrollment date</th>
                    <th className="py-2.5">Progress</th>
                  </tr>
                </thead>
                <tbody>
                  {course.learners.map((learner) => (
                    <tr key={learner.learner_id} className="border-b border-slate-100">
                      <td className="py-2.5">{learner.name}</td>
                      <td className="py-2.5">{new Date(learner.enrollment_date).toLocaleDateString()}</td>
                      <td className="py-2.5">
                        {learner.current_progress_percentage}%{" "}
                        <ProgressBandBadge band={learner.progress_band} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
