import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getCourse } from "../../api/coursesApi";
import { useAuth } from "../../contexts/AuthContext";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CourseStateBadge } from "../../components/ui/Badge";
import { EmptyState } from "../../components/ui/EmptyState";
import { Spinner } from "../../components/ui/Spinner";
import { getCreatedCourseIds, recordCreatedCourse } from "../../lib/instructorCourses";
import type { Course } from "../../types/course";
import { CreateCourseModal } from "./CreateCourseModal";

export function InstructorCoursesPage() {
  const { user } = useAuth();
  const [courses, setCourses] = useState<Course[] | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  async function loadCourses() {
    if (!user) return;
    const ids = getCreatedCourseIds(user.userId);
    const results = await Promise.all(ids.map((id) => getCourse(id).catch(() => null)));
    setCourses(results.filter((course): course is Course => course !== null));
  }

  useEffect(() => {
    void loadCourses();
  }, [user]);

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">My Courses</h1>
          <p className="text-sm text-slate-500">Manage your courses, modules, lessons, and quizzes.</p>
        </div>
        <Button onClick={() => setShowCreate(true)}>+ New Course</Button>
      </div>

      {courses === null && <Spinner label="Loading courses..." />}

      {courses !== null && courses.length === 0 && (
        <EmptyState title="No courses yet">
          <p>Create your first course to start building modules, lessons, and quizzes.</p>
          <Button className="mt-3" onClick={() => setShowCreate(true)}>
            + New Course
          </Button>
        </EmptyState>
      )}

      {courses !== null && courses.length > 0 && (
        <div className="grid grid-cols-[repeat(auto-fill,minmax(280px,1fr))] gap-4">
          {courses.map((course) => (
            <Card key={course.course_id}>
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <CourseStateBadge state={course.state} />
                <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-500">
                  {course.category}
                </span>
                <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-500">
                  {course.difficulty}
                </span>
              </div>
              <h2 className="mb-1 text-base font-semibold">{course.title}</h2>
              <p className="mb-3 text-sm text-slate-500">{course.description}</p>
              <div className="flex gap-3 text-sm font-semibold">
                <Link to={`/instructor/courses/${course.course_id}/content`} className="text-blue-600">
                  Manage content
                </Link>
                <Link to={`/instructor/courses/${course.course_id}/lifecycle`} className="text-blue-600">
                  Publish &amp; lifecycle
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}

      {showCreate && (
        <CreateCourseModal
          onClose={() => setShowCreate(false)}
          onCreated={(course) => {
            if (user) recordCreatedCourse(user.userId, course.course_id);
            setCourses((prev) => [...(prev ?? []), course]);
            setShowCreate(false);
          }}
        />
      )}
    </div>
  );
}
