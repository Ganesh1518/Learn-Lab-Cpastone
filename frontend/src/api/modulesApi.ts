import { apiFetch } from "./client";
import type { Lesson, Module } from "../types/course";

export function listModules(courseId: string): Promise<{ items: Module[] }> {
  return apiFetch<{ items: Module[] }>(`/api/courses/${courseId}/modules`);
}

export function addModule(courseId: string, title: string, order: number): Promise<Module> {
  return apiFetch<Module>(`/api/courses/${courseId}/modules`, {
    method: "POST",
    body: { title, order },
  });
}

export function listLessons(courseId: string, moduleId: string): Promise<{ items: Lesson[] }> {
  return apiFetch<{ items: Lesson[] }>(`/api/courses/${courseId}/modules/${moduleId}/lessons`);
}

export function addLesson(
  courseId: string,
  moduleId: string,
  title: string,
  content: string,
  order: number,
): Promise<Lesson> {
  return apiFetch<Lesson>(`/api/courses/${courseId}/modules/${moduleId}/lessons`, {
    method: "POST",
    body: { title, content, order },
  });
}
