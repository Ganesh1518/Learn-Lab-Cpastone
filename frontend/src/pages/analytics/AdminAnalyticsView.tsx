import { getAdminAnalytics, getAdminEngagement, listAdminCourses } from "../../api/adminApi";
import { Alert } from "../../components/ui/Alert";
import { CourseStateBadge } from "../../components/ui/Badge";
import { Spinner } from "../../components/ui/Spinner";
import { useAsync } from "../../hooks/useAsync";
import type { AdminAnalyticsResponse, AdminEngagementResponse } from "../../types/analytics";
import type { Course } from "../../types/course";
import { BandBars } from "./BandBars";

interface AdminAnalyticsData {
  stats: AdminAnalyticsResponse;
  engagement: AdminEngagementResponse;
  courses: Course[];
}

async function loadAdminAnalytics(): Promise<AdminAnalyticsData> {
  const stats = await getAdminAnalytics();
  const engagement = await getAdminEngagement();
  const { items: courses } = await listAdminCourses({ limit: 100 });
  return { stats, engagement, courses };
}

export function AdminAnalyticsView() {
  const { data, error, loading } = useAsync(loadAdminAnalytics, []);

  if (loading) return <Spinner label="Loading analytics..." />;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!data) return null;

  const { stats, engagement, courses } = data;

  return (
    <div>
      <div className="mb-6 grid grid-cols-[repeat(auto-fit,minmax(180px,1fr))] gap-3.5">
        {[
          ["Total enrollments", stats.total_enrollments],
          ["Total courses", stats.total_courses],
          ["Total learners", stats.total_learners],
          ["Total instructors", stats.total_instructors],
          ["Avg. progress", `${engagement.average_progress_percentage}%`],
        ].map(([label, value]) => (
          <div key={label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-1.5 text-xs uppercase tracking-wide text-slate-500">{label}</div>
            <div className="text-2xl font-bold">{value}</div>
          </div>
        ))}
      </div>

      <div className="mb-5 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-sm font-semibold">Learners by progress band (system-wide)</h2>
        <BandBars counts={engagement.learner_count_by_band} />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-sm font-semibold">All courses</h2>
        {courses.length === 0 ? (
          <p className="text-sm text-slate-500">No courses yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b-2 border-slate-200 text-left text-slate-500">
                <th className="py-2.5">Title</th>
                <th className="py-2.5">Category</th>
                <th className="py-2.5">State</th>
              </tr>
            </thead>
            <tbody>
              {courses.map((course) => (
                <tr key={course.course_id} className="border-b border-slate-100">
                  <td className="py-2.5">{course.title}</td>
                  <td className="py-2.5">{course.category}</td>
                  <td className="py-2.5">
                    <CourseStateBadge state={course.state} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
