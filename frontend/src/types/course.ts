export type Difficulty = "beginner" | "intermediate" | "advanced";
export type CourseState = "DRAFT" | "PUBLISHED" | "UNPUBLISHED" | "ARCHIVED";

export interface Course {
  course_id: string;
  title: string;
  description: string;
  category: string;
  difficulty: Difficulty;
  state: CourseState;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface CourseCatalogItem {
  course_id: string;
  title: string;
  description: string;
  category: string;
  difficulty: Difficulty;
  instructor_name: string;
  enrollment_button_enabled: boolean;
}

export interface CourseCatalogResponse {
  items: CourseCatalogItem[];
  page: number;
  limit: number;
  total_count: number;
}

export interface CreateCourseRequest {
  title: string;
  description: string;
  category: string;
  difficulty: Difficulty;
}

export interface CourseStateUpdateResponse {
  course_id: string;
  state: CourseState;
  updated_at: string;
}

export interface Module {
  module_id: string;
  course_id: string;
  title: string;
  order: number;
}

export interface Lesson {
  lesson_id: string;
  module_id: string;
  title: string;
  content: string;
  order: number;
}

export interface CourseAnalyticsResponse {
  learner_count_by_band: Record<string, number>;
}

export interface LearnerProgressItem {
  learner_id: string;
  email: string;
  name: string;
  current_progress_percentage: number;
  progress_band: string;
  enrollment_date: string;
}
