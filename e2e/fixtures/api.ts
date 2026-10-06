import type { APIRequestContext } from "@playwright/test";

import { API_BASE_URL } from "./constants";

export type Role = "learner" | "instructor" | "admin";

async function unwrap<T>(response: { ok(): boolean; json(): Promise<unknown>; status(): number }): Promise<T> {
  const body = await response.json();
  if (!response.ok()) {
    const err = body as { error?: { code?: string; message?: string } };
    throw new Error(`API error ${response.status()}: ${err.error?.code} ${err.error?.message}`);
  }
  return body as T;
}

export async function registerLearner(
  request: APIRequestContext,
  params: { email: string; password: string; name: string },
): Promise<{ user_id: string; email: string; role: Role }> {
  const res = await request.post(`${API_BASE_URL}/api/auth/register`, { data: params });
  return unwrap(res);
}

export async function login(
  request: APIRequestContext,
  params: { email: string; password: string },
): Promise<string> {
  const res = await request.post(`${API_BASE_URL}/api/auth/login`, { data: params });
  const body = await unwrap<{ access_token: string }>(res);
  return body.access_token;
}

export async function createUserAsAdmin(
  request: APIRequestContext,
  adminToken: string,
  params: { email: string; password: string; name: string; role: Role },
): Promise<{ user_id: string; email: string; role: Role }> {
  const res = await request.post(`${API_BASE_URL}/api/admin/users`, {
    headers: { Authorization: `Bearer ${adminToken}` },
    data: params,
  });
  return unwrap(res);
}

export async function createCourse(
  request: APIRequestContext,
  instructorToken: string,
  params: { title: string; description: string; category: string; difficulty: string },
): Promise<{ course_id: string; state: string }> {
  const res = await request.post(`${API_BASE_URL}/api/courses`, {
    headers: { Authorization: `Bearer ${instructorToken}` },
    data: params,
  });
  return unwrap(res);
}

export async function addModule(
  request: APIRequestContext,
  instructorToken: string,
  courseId: string,
  params: { title: string; order: number },
): Promise<{ module_id: string }> {
  const res = await request.post(`${API_BASE_URL}/api/courses/${courseId}/modules`, {
    headers: { Authorization: `Bearer ${instructorToken}` },
    data: params,
  });
  return unwrap(res);
}

export async function addLesson(
  request: APIRequestContext,
  instructorToken: string,
  courseId: string,
  moduleId: string,
  params: { title: string; content: string; order: number },
): Promise<{ lesson_id: string }> {
  const res = await request.post(
    `${API_BASE_URL}/api/courses/${courseId}/modules/${moduleId}/lessons`,
    { headers: { Authorization: `Bearer ${instructorToken}` }, data: params },
  );
  return unwrap(res);
}

export async function updateCourseState(
  request: APIRequestContext,
  token: string,
  courseId: string,
  state: string,
): Promise<{ status: number; body: unknown }> {
  const res = await request.patch(`${API_BASE_URL}/api/courses/${courseId}/state`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { state },
  });
  return { status: res.status(), body: await res.json() };
}

export async function createQuiz(
  request: APIRequestContext,
  instructorToken: string,
  courseId: string,
  lessonId: string,
  title: string,
): Promise<{ quiz_id: string }> {
  const res = await request.post(
    `${API_BASE_URL}/api/courses/${courseId}/lessons/${lessonId}/quiz`,
    { headers: { Authorization: `Bearer ${instructorToken}` }, data: { title } },
  );
  return unwrap(res);
}

export async function addQuestion(
  request: APIRequestContext,
  instructorToken: string,
  quizId: string,
  params: {
    type: "MCQ" | "TRUE_FALSE";
    text: string;
    options?: string[];
    correct_answer: string | boolean;
    order: number;
  },
): Promise<{ question_id: string }> {
  const res = await request.post(`${API_BASE_URL}/api/quizzes/${quizId}/questions`, {
    headers: { Authorization: `Bearer ${instructorToken}` },
    data: params,
  });
  return unwrap(res);
}

export async function enroll(
  request: APIRequestContext,
  learnerToken: string,
  courseId: string,
): Promise<{ status: number; body: { enrollment_id?: string; error?: { code: string } } }> {
  const res = await request.post(`${API_BASE_URL}/api/enrollments`, {
    headers: { Authorization: `Bearer ${learnerToken}` },
    data: { course_id: courseId },
  });
  return { status: res.status(), body: await res.json() };
}

export async function getJson(
  request: APIRequestContext,
  token: string | null,
  path: string,
): Promise<{ status: number; body: any }> {
  const res = await request.get(`${API_BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  return { status: res.status(), body: await res.json() };
}

export async function postJson(
  request: APIRequestContext,
  token: string | null,
  path: string,
  data: unknown,
): Promise<{ status: number; body: any }> {
  const res = await request.post(`${API_BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    data,
  });
  return { status: res.status(), body: await res.json() };
}
