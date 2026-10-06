import { apiFetch } from "./client";
import type {
  Course,
  CourseAnalyticsResponse,
  CourseCatalogResponse,
  CourseState,
  CourseStateUpdateResponse,
  CreateCourseRequest,
  LearnerProgressItem,
} from "../types/course";

export interface BrowseCoursesParams {
  search?: string;
  category?: string;
  difficulty?: string;
  page?: number;
  limit?: number;
}

function toQueryString(params: Record<string, string | number | undefined>): string {
  const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== "");
  if (entries.length === 0) return "";
  const search = new URLSearchParams(entries.map(([k, v]) => [k, String(v)]));
  return `?${search.toString()}`;
}

export function browseCourses(params: BrowseCoursesParams = {}): Promise<CourseCatalogResponse> {
  return apiFetch<CourseCatalogResponse>(`/api/courses${toQueryString({ ...params })}`);
}

export function getCourse(courseId: string): Promise<Course> {
  return apiFetch<Course>(`/api/courses/${courseId}`);
}

export function createCourse(body: CreateCourseRequest): Promise<Course> {
  return apiFetch<Course>("/api/courses", { method: "POST", body });
}

export function updateCourseState(
  courseId: string,
  state: CourseState,
): Promise<CourseStateUpdateResponse> {
  return apiFetch<CourseStateUpdateResponse>(`/api/courses/${courseId}/state`, {
    method: "PATCH",
    body: { state },
  });
}

export function getCourseAnalytics(courseId: string): Promise<CourseAnalyticsResponse> {
  return apiFetch<CourseAnalyticsResponse>(`/api/courses/${courseId}/analytics`);
}

export function getCourseLearners(
  courseId: string,
): Promise<{ items: LearnerProgressItem[] }> {
  return apiFetch<{ items: LearnerProgressItem[] }>(`/api/courses/${courseId}/learners`);
}

export function listMyCourses(): Promise<{ items: Course[] }> {
  return apiFetch<{ items: Course[] }>("/api/courses/mine");
}
