import { apiFetch } from "./client";
import type { EnrollmentResponse, LessonCompletionResponse, ProgressResponse } from "../types/enrollment";

export function createEnrollment(courseId: string): Promise<EnrollmentResponse> {
  return apiFetch<EnrollmentResponse>("/api/enrollments", {
    method: "POST",
    body: { course_id: courseId },
  });
}

export function getProgress(enrollmentId: string): Promise<ProgressResponse> {
  return apiFetch<ProgressResponse>(`/api/enrollments/${enrollmentId}/progress`);
}

export function completeLesson(
  enrollmentId: string,
  lessonId: string,
): Promise<LessonCompletionResponse> {
  return apiFetch<LessonCompletionResponse>(
    `/api/enrollments/${enrollmentId}/lessons/${lessonId}/complete`,
    { method: "POST" },
  );
}
