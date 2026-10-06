import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getCourse } from "../../api/coursesApi";
import { addModule, listModules } from "../../api/modulesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { CourseStateBadge } from "../../components/ui/Badge";
import { Spinner } from "../../components/ui/Spinner";
import { useAsync } from "../../hooks/useAsync";
import type { Course, Module } from "../../types/course";
import { AddModuleForm } from "./AddModuleForm";
import { ModuleCard } from "./ModuleCard";

async function loadCourseWithModules(courseId: string): Promise<{ course: Course; modules: Module[] }> {
  const course = await getCourse(courseId);
  const { items: modules } = await listModules(courseId);
  return { course, modules };
}

export function CourseContentPage() {
  const { courseId } = useParams<{ courseId: string }>();
  const { data, error, loading, reload } = useAsync(
    () => loadCourseWithModules(courseId ?? ""),
    [courseId],
  );
  const [showAddModule, setShowAddModule] = useState(false);

  if (loading) return <Spinner label="Loading course..." />;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!data || !courseId) return null;

  const { course, modules } = data;
  const editable = course.state === "DRAFT";
  const safeCourseId = courseId;

  async function handleAddModule(title: string, order: number) {
    await addModule(safeCourseId, title, order);
    setShowAddModule(false);
    reload();
  }

  return (
    <div>
      <Link to="/instructor/courses" className="text-sm text-slate-500">
        My Courses
      </Link>
      <h1 className="mt-1 flex items-center gap-2 text-xl font-bold">
        {course.title} <CourseStateBadge state={course.state} />
      </h1>
      <p className="mb-4 text-sm text-slate-500">
        Add and reorder modules and lessons. Content is editable while the course is DRAFT.
      </p>

      {!editable && (
        <Alert tone="danger">This course is no longer editable — only DRAFT courses can be modified.</Alert>
      )}

      {modules.map((module) => (
        <ModuleCard key={module.module_id} courseId={courseId} module={module} editable={editable} />
      ))}

      {editable && !showAddModule && (
        <Button variant="secondary" onClick={() => setShowAddModule(true)}>
          + Add module
        </Button>
      )}
      {editable && showAddModule && (
        <AddModuleForm
          nextOrder={modules.length + 1}
          onCancel={() => setShowAddModule(false)}
          onSubmit={handleAddModule}
        />
      )}
    </div>
  );
}
