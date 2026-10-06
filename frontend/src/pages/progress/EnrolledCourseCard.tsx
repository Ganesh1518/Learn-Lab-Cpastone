import { useState } from "react";

import { completeLesson } from "../../api/enrollmentsApi";
import { Button } from "../../components/ui/Button";
import { ProgressBandBadge } from "../../components/ui/Badge";
import type { Lesson } from "../../types/course";
import type { ProgressResponse } from "../../types/enrollment";

export interface EnrolledCourse {
  enrollment_id: string;
  course_title: string;
  enrolled_at: string;
  progress: ProgressResponse;
  lessons: Lesson[];
  completedLessonIds: Set<string>;
}

export function EnrolledCourseCard({ course }: { course: EnrolledCourse }) {
  const [completed, setCompleted] = useState(course.completedLessonIds);

  async function handleComplete(lessonId: string) {
    await completeLesson(course.enrollment_id, lessonId);
    setCompleted((prev) => new Set(prev).add(lessonId));
  }

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="mb-1 text-base font-semibold">{course.course_title}</h2>
      <p className="mb-3.5 text-xs text-slate-500">
        Enrolled {new Date(course.enrolled_at).toLocaleDateString()}
      </p>
      <div className="mb-1.5 flex items-center gap-2.5">
        <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-200">
          <div
            className="h-full rounded-full bg-blue-600"
            style={{ width: `${course.progress.progress_percentage}%` }}
          />
        </div>
        <span className="min-w-[40px] text-right text-sm font-bold">
          {course.progress.progress_percentage}%
        </span>
      </div>
      <div className="mb-3.5">
        <ProgressBandBadge band={course.progress.progress_band} /> &middot;{" "}
        {course.progress.completed_lessons} of {course.progress.total_lessons} lessons
      </div>
      <div className="border-t border-slate-100 pt-2.5">
        {course.lessons.map((lesson) => {
          const done = completed.has(lesson.lesson_id);
          return (
            <div key={lesson.lesson_id} className="flex items-center justify-between py-1.5 text-sm">
              <span className="flex items-center gap-2">
                {done && <span className="font-bold text-green-600">&#10003;</span>}
                {lesson.title}
              </span>
              <Button className="px-2.5 py-1 text-xs" disabled={done} onClick={() => handleComplete(lesson.lesson_id)}>
                {done ? "Completed" : "Mark complete"}
              </Button>
            </div>
          );
        })}
      </div>
      <p className="mt-2.5 text-xs italic text-slate-400">
        Marking a lesson complete is one-way and cannot be undone.
      </p>
    </article>
  );
}
