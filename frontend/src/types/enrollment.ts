export interface EnrollmentResponse {
  enrollment_id: string;
  learner_id: string;
  course_id: string;
  enrolled_at: string;
}

export interface ProgressResponse {
  enrollment_id: string;
  progress_percentage: number;
  progress_band: string;
  completed_lessons: number;
  total_lessons: number;
}

export interface LessonCompletionResponse {
  completion_id: string;
  learner_id: string;
  lesson_id: string;
  completed_at: string;
}

export interface LearnerCourseProgressItem {
  course_id: string;
  course_title: string;
  enrollment_id: string;
  progress_percentage: number;
  progress_band: string;
}
