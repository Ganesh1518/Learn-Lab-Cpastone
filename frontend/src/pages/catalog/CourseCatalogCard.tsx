import { Link } from "react-router-dom";

import type { CourseCatalogItem } from "../../types/course";

export function CourseCatalogCard({ course }: { course: CourseCatalogItem }) {
  return (
    <article className="flex flex-col rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-1.5 text-base font-semibold">{course.title}</h2>
      <div className="mb-2 flex gap-1.5">
        <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-500">
          {course.category}
        </span>
        <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-500">
          {course.difficulty}
        </span>
      </div>
      <p className="mb-2.5 flex-1 text-sm text-slate-500">{course.description}</p>
      <p className="mb-3 text-xs text-slate-500">Taught by {course.instructor_name}</p>
      <Link
        to={`/catalog/${course.course_id}`}
        className="inline-flex w-fit items-center rounded-md bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
      >
        View course
      </Link>
    </article>
  );
}
