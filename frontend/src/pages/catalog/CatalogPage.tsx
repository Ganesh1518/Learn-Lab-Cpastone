import { useEffect, useState, type FormEvent } from "react";

import { ApiError } from "../../api/client";
import { browseCourses } from "../../api/coursesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { EmptyState } from "../../components/ui/EmptyState";
import { SelectField } from "../../components/ui/Field";
import { Spinner } from "../../components/ui/Spinner";
import type { CourseCatalogItem } from "../../types/course";
import { CourseCatalogCard } from "./CourseCatalogCard";

const LIMIT = 10;

export function CatalogPage() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<{ items: CourseCatalogItem[]; total_count: number } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function runSearch(targetPage: number) {
    setResult(null);
    setError(null);
    try {
      const response = await browseCourses({ search, category, difficulty, page: targetPage, limit: LIMIT });
      setResult(response);
      setPage(targetPage);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load the course catalog.");
    }
  }

  useEffect(() => {
    void runSearch(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void runSearch(1);
  }

  const totalPages = result ? Math.max(1, Math.ceil(result.total_count / LIMIT)) : 1;

  return (
    <div>
      <h1 className="text-2xl font-bold">Course Catalog</h1>
      <p className="mb-5 text-sm text-slate-500">Browse published courses. No account required to search.</p>

      <form
        onSubmit={handleSubmit}
        role="search"
        aria-label="Course filters"
        className="mb-5 flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
      >
        <div className="min-w-[240px] flex-1">
          <label htmlFor="search" className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Search title or keyword
          </label>
          <input
            id="search"
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="e.g. python, data structures"
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <SelectField label="Category" id="category" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All categories</option>
          <option value="programming">Programming</option>
          <option value="design">Design</option>
          <option value="data-science">Data Science</option>
        </SelectField>
        <SelectField label="Difficulty" id="difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="">All difficulties</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </SelectField>
        <Button type="submit">Search</Button>
      </form>

      {error && <Alert tone="danger">{error}</Alert>}
      {result === null && !error && <Spinner label="Loading courses..." />}

      {result !== null && (
        <>
          <p className="mb-3 text-sm text-slate-500">
            Showing {result.items.length === 0 ? 0 : (page - 1) * LIMIT + 1}&ndash;
            {(page - 1) * LIMIT + result.items.length} of {result.total_count} published courses
          </p>

          {result.items.length === 0 ? (
            <EmptyState title="No courses match your filters">
              <p>Try a different search term or clear your filters.</p>
            </EmptyState>
          ) : (
            <div className="grid grid-cols-[repeat(auto-fill,minmax(280px,1fr))] gap-4">
              {result.items.map((course) => (
                <CourseCatalogCard key={course.course_id} course={course} />
              ))}
            </div>
          )}

          <nav aria-label="Catalog pagination" className="mt-7 flex items-center justify-center gap-3">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => runSearch(page - 1)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40"
            >
              &larr; Previous
            </button>
            <span className="text-sm text-slate-500">
              Page {page} of {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => runSearch(page + 1)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40"
            >
              Next &rarr;
            </button>
          </nav>
        </>
      )}
    </div>
  );
}
