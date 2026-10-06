export interface AdminAnalyticsResponse {
  total_enrollments: number;
  total_courses: number;
  total_learners: number;
  total_instructors: number;
}

export interface AdminEngagementResponse {
  average_progress_percentage: number;
  learner_count_by_band: Record<string, number>;
}
