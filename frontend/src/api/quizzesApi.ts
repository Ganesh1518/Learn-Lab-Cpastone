import { apiFetch } from "./client";
import type {
  AttemptListItem,
  AttemptResponse,
  CreateQuestionRequest,
  QuestionListItem,
  Quiz,
} from "../types/quiz";

export function createQuiz(courseId: string, lessonId: string, title: string): Promise<Quiz> {
  return apiFetch<Quiz>(`/api/courses/${courseId}/lessons/${lessonId}/quiz`, {
    method: "POST",
    body: { title },
  });
}

export function getQuiz(quizId: string): Promise<Quiz> {
  return apiFetch<Quiz>(`/api/quizzes/${quizId}`);
}

export function getQuizByLesson(lessonId: string): Promise<Quiz> {
  return apiFetch<Quiz>(`/api/lessons/${lessonId}/quiz`);
}

export function addQuestion(quizId: string, body: CreateQuestionRequest): Promise<QuestionListItem> {
  return apiFetch<QuestionListItem>(`/api/quizzes/${quizId}/questions`, { method: "POST", body });
}

export function listQuestions(quizId: string): Promise<{ items: QuestionListItem[] }> {
  return apiFetch<{ items: QuestionListItem[] }>(`/api/quizzes/${quizId}/questions`);
}

export function submitAttempt(
  quizId: string,
  answers: Record<string, string | boolean>,
): Promise<AttemptResponse> {
  return apiFetch<AttemptResponse>(`/api/quizzes/${quizId}/attempts`, {
    method: "POST",
    body: { answers },
  });
}

export function listAttempts(quizId: string): Promise<{ items: AttemptListItem[] }> {
  return apiFetch<{ items: AttemptListItem[] }>(`/api/quizzes/${quizId}/attempts`);
}
