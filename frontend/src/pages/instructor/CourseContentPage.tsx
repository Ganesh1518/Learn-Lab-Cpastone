import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getCourse } from "../../api/coursesApi";
import { addModule, listModules } from "../../api/modulesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { CourseStateBadge } from "../../components/ui/Badge";
import { Spinner } from "../../components/ui/Spinner";
import type { Course, Module } from "../../types/course";
import { AddModuleForm } from "./AddModuleForm";
import { ModuleCard } from "./ModuleCard";

export function CourseContentPage() {
  const { courseId } = useParams<{ courseId: string }>();
  const [course, setCourse] = useState<Course | null>(null);
  const [modules, setModules] = useState<Module[] | null>(null);
  const [showAddModule, setShowAddModule] = useState(false);

  useEffect(() => {
    if (!courseId) return;
    void getCourse(courseId).then(setCourse);
    void listModules(courseId).then((res) => setModules(res.items));
  }, [courseId]);

  if (!courseId || !course || modules === null) {
    return <Spinner label="Loading course..." />;
  }

  const editable = course.state === "DRAFT";

  async function handleAddModule(title: string, order: number) {
    const module = await addModule(courseId!, title, order);
    setModules((prev) => [...(prev ?? []), module].sort((a, b) => a.order - b.order));
    setShowAddModule(false);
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
