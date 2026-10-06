export type QuestionType = "MCQ" | "TRUE_FALSE";

export interface Quiz {
  quiz_id: string;
  lesson_id: string;
  title: string;
  question_count: number;
}

export interface QuestionListItem {
  question_id: string;
  type: QuestionType;
  text: string;
  options: string[] | null;
  order: number;
}

export interface CreateQuestionRequest {
  type: QuestionType;
  text: string;
  options?: string[];
  correct_answer: string | boolean;
  order: number;
}

export interface AttemptResponse {
  attempt_id: string;
  quiz_id: string;
  learner_id: string;
  score: number;
  submitted_at: string;
  correct_answers: Record<string, string>;
}

export interface AttemptListItem {
  attempt_id: string;
  score: number;
  submitted_at: string;
}
