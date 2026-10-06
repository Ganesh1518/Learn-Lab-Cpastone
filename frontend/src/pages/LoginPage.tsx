import { useEffect, useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { ApiError } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { InputField } from "../components/ui/Field";
import { useAuth } from "../contexts/AuthContext";

const roleHome: Record<string, string> = {
  learner: "/my-courses",
  instructor: "/instructor/courses",
  admin: "/analytics",
};

export function LoginPage() {
  const { login, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [rateLimited, setRateLimited] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setRateLimited(false);
    setSubmitting(true);
    try {
      await login(email, password);
      const from = (location.state as { from?: Location })?.from?.pathname;
      // Only navigate here when returning to a specific page the user was redirected from.
      // Otherwise, let the `user`-dependent effect below send them to their role's home page —
      // navigating to "/" here would race ahead of it and land everyone on /catalog instead.
      if (from) {
        navigate(from, { replace: true });
      }
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === "RATE_LIMITED") {
          setRateLimited(true);
        }
        setError(err.message);
      } else {
        setError("Log in failed. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  useEffect(() => {
    if (user) {
      navigate(roleHome[user.role] ?? "/", { replace: true });
    }
  }, [user, navigate]);

  return (
    <div className="flex min-h-[80vh] items-center justify-center">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="mb-1 text-lg font-bold">LearnLab</div>
        <h1 className="mb-1 text-xl font-bold">Welcome back</h1>
        <p className="mb-6 text-sm text-slate-500">Log in to continue your learning.</p>

        {error && <Alert tone={rateLimited ? "warning" : "danger"}>{error}</Alert>}

        <form onSubmit={handleSubmit} noValidate>
          <InputField
            label="Email address"
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <InputField
            label="Password"
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          <Button type="submit" className="w-full" disabled={submitting || rateLimited}>
            {submitting ? "Logging in..." : "Log in"}
          </Button>
        </form>

        <p className="mt-5 text-center text-sm text-slate-500">
          Don&apos;t have an account?{" "}
          <Link to="/register" className="font-semibold text-blue-600">
            Register
          </Link>
        </p>
      </div>
    </div>
  );
}
