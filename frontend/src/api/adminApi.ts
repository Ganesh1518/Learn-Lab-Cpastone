import { apiFetch } from "./client";
import type { AdminAnalyticsResponse, AdminEngagementResponse } from "../types/analytics";
import type { Course } from "../types/course";

export function getAdminAnalytics(): Promise<AdminAnalyticsResponse> {
  return apiFetch<AdminAnalyticsResponse>("/api/admin/analytics");
}

export function getAdminEngagement(): Promise<AdminEngagementResponse> {
  return apiFetch<AdminEngagementResponse>("/api/admin/analytics/engagement");
}

export interface AdminCoursesParams {
  state?: string;
  category?: string;
  instructor_id?: string;
  page?: number;
  limit?: number;
}

export function listAdminCourses(
  params: AdminCoursesParams = {},
): Promise<{ items: Course[]; page: number; limit: number; total_count: number }> {
  const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== "");
  const qs = entries.length
    ? `?${new URLSearchParams(entries.map(([k, v]) => [k, String(v)])).toString()}`
    : "";
  return apiFetch<{ items: Course[]; page: number; limit: number; total_count: number }>(
    `/api/admin/courses${qs}`,
  );
}
