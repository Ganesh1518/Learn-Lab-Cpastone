import { useState } from "react";

import { useAuth } from "../../contexts/AuthContext";
import { AdminAnalyticsView } from "./AdminAnalyticsView";
import { InstructorAnalyticsView } from "./InstructorAnalyticsView";

export function AnalyticsPage() {
  const { user } = useAuth();
  const [view, setView] = useState<"instructor" | "admin">(user?.role === "admin" ? "admin" : "instructor");

  return (
    <div>
      {user?.role === "admin" ? (
        <>
          <div role="tablist" aria-label="Analytics view" className="mb-4 inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
            <button
              type="button"
              role="tab"
              aria-selected={view === "instructor"}
              onClick={() => setView("instructor")}
              className={`rounded-md px-3.5 py-1.5 text-sm font-semibold ${view === "instructor" ? "bg-white text-blue-600 shadow-sm" : "text-slate-500"}`}
            >
              Instructor view
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={view === "admin"}
              onClick={() => setView("admin")}
              className={`rounded-md px-3.5 py-1.5 text-sm font-semibold ${view === "admin" ? "bg-white text-blue-600 shadow-sm" : "text-slate-500"}`}
            >
              Admin view
            </button>
          </div>
          <h1 className="mb-1 text-2xl font-bold">{view === "admin" ? "System Analytics" : "Course Analytics"}</h1>
          {view === "admin" ? <AdminAnalyticsView /> : <InstructorAnalyticsView />}
        </>
      ) : (
        <>
          <h1 className="mb-4 text-2xl font-bold">Course Analytics</h1>
          <InstructorAnalyticsView />
        </>
      )}
    </div>
  );
}
