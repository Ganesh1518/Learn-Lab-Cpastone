import { Link, Outlet } from "react-router-dom";

import { Badge } from "../ui/Badge";
import { useAuth } from "../../contexts/AuthContext";

const roleHome: Record<string, string> = {
  learner: "/my-courses",
  instructor: "/instructor/courses",
  admin: "/analytics",
};

export function AppLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4">
        <Link to={user ? roleHome[user.role] : "/"} className="text-lg font-bold text-slate-900">
          LearnLab
        </Link>
        <nav className="flex items-center gap-4 text-sm">
          <Link to="/catalog" className="font-semibold text-blue-600 hover:text-blue-700">
            Catalog
          </Link>
          {user?.role === "learner" && (
            <Link to="/my-courses" className="font-semibold text-blue-600 hover:text-blue-700">
              My Courses
            </Link>
          )}
          {user?.role === "instructor" && (
            <Link to="/instructor/courses" className="font-semibold text-blue-600 hover:text-blue-700">
              My Courses
            </Link>
          )}
          {(user?.role === "instructor" || user?.role === "admin") && (
            <Link to="/analytics" className="font-semibold text-blue-600 hover:text-blue-700">
              Analytics
            </Link>
          )}
          {user ? (
            <div className="flex items-center gap-2 text-slate-600">
              <span>{user.email}</span>
              <Badge tone="blue">{user.role}</Badge>
              <button
                type="button"
                onClick={logout}
                className="font-semibold text-slate-500 hover:text-slate-700"
              >
                Log out
              </button>
            </div>
          ) : (
            <Link to="/login" className="font-semibold text-blue-600 hover:text-blue-700">
              Log in
            </Link>
          )}
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-8">
        <Outlet />
      </main>
    </div>
  );
}
