import { apiFetch } from "./client";
import type { LearnerCourseProgressItem } from "../types/enrollment";

export function listLearnerProgress(
  learnerId: string,
): Promise<{ items: LearnerCourseProgressItem[] }> {
  return apiFetch<{ items: LearnerCourseProgressItem[] }>(`/api/learners/${learnerId}/progress`);
}
