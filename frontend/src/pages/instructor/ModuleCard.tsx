import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { addLesson, listLessons } from "../../api/modulesApi";
import { Button } from "../../components/ui/Button";
import { getLessonQuizId } from "../../lib/lessonQuizzes";
import type { Lesson, Module } from "../../types/course";
import { AddLessonForm } from "./AddLessonForm";

interface ModuleCardProps {
  courseId: string;
  module: Module;
  editable: boolean;
}

export function ModuleCard({ courseId, module, editable }: ModuleCardProps) {
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [showAddLesson, setShowAddLesson] = useState(false);

  useEffect(() => {
    void listLessons(courseId, module.module_id).then((res) => setLessons(res.items));
  }, [courseId, module.module_id]);

  async function handleAddLesson(title: string, content: string, order: number) {
    const lesson = await addLesson(courseId, module.module_id, title, content, order);
    setLessons((prev) => [...prev, lesson].sort((a, b) => a.order - b.order));
    setShowAddLesson(false);
  }

  return (
    <article className="mb-4 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-3">
        <h2 className="flex items-center gap-2 text-sm font-semibold">
          {module.order}. {module.title}
          <span className="rounded-md border border-slate-300 bg-white px-1.5 py-0.5 text-xs text-slate-500">
            order {module.order}
          </span>
        </h2>
      </div>
      {lessons.map((lesson) => (
        <div key={lesson.lesson_id} className="flex items-center justify-between border-b border-slate-100 px-4 py-3 text-sm">
          <div>
            <div className="font-medium">
              {lesson.order}. {lesson.title}
            </div>
            <div className="max-w-md truncate text-xs text-slate-500">{lesson.content}</div>
          </div>
          <div className="flex items-center gap-2">
            {editable && (
              <Link
                to={`/instructor/courses/${courseId}/lessons/${lesson.lesson_id}/quiz`}
                className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-semibold text-blue-600"
              >
                {getLessonQuizId(lesson.lesson_id) ? "Quiz" : "+ Add quiz"}
              </Link>
            )}
            <div className="rounded-md border border-slate-300 bg-white px-1.5 py-0.5 text-xs text-slate-500">
              order {lesson.order}
            </div>
          </div>
        </div>
      ))}
      <div className="px-4 py-3">
        {editable && !showAddLesson && (
          <Button variant="secondary" className="text-xs" onClick={() => setShowAddLesson(true)}>
            + Add lesson
          </Button>
        )}
        {showAddLesson && (
          <AddLessonForm
            nextOrder={lessons.length + 1}
            onCancel={() => setShowAddLesson(false)}
            onSubmit={handleAddLesson}
          />
        )}
      </div>
    </article>
  );
}
