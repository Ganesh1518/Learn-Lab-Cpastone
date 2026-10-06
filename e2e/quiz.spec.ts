import { expect, test } from "@playwright/test";

import {
  addLesson,
  addModule,
  createCourse,
  createUserAsAdmin,
  enroll,
  getJson,
  login,
  postJson,
  registerLearner,
  updateCourseState,
} from "./fixtures/api";
import { SEED_ADMIN, uniqueEmail } from "./fixtures/constants";

/**
 * S-QUIZ: quiz creation, quiz taking, deterministic scoring, and answer-key protection
 * (AC-05 Quiz Engine, AC-06 Multi-Attempt).
 */
test.describe("S-QUIZ: quiz authoring and grading", () => {
  async function setupCourseWithLesson(request: import("@playwright/test").APIRequestContext) {
    const adminToken = await login(request, SEED_ADMIN);
    const instructorEmail = uniqueEmail("quiz-instructor");
    const instructorPassword = "InstructorPass123!";
    await createUserAsAdmin(request, adminToken, {
      email: instructorEmail,
      password: instructorPassword,
      name: "Quiz Instructor",
      role: "instructor",
    });
    const instructorToken = await login(request, {
      email: instructorEmail,
      password: instructorPassword,
    });
    const course = await createCourse(request, instructorToken, {
      title: `Quiz Course ${Date.now()}`,
      description: "desc",
      category: "programming",
      difficulty: "beginner",
    });
    const module = await addModule(request, instructorToken, course.course_id, {
      title: "M1",
      order: 1,
    });
    const lesson = await addLesson(request, instructorToken, course.course_id, module.module_id, {
      title: "L1",
      content: "content",
      order: 1,
    });
    return { instructorEmail, instructorPassword, instructorToken, course, lesson };
  }

  test("AC-05: instructor builds a quiz with an MCQ and a TRUE_FALSE question via the UI", async ({
    page,
    request,
  }) => {
    const { instructorEmail, instructorPassword, course, lesson } = await setupCourseWithLesson(request);

    await page.goto("/login");
    await page.getByLabel("Email address").fill(instructorEmail);
    await page.getByLabel("Password").fill(instructorPassword);
    const instructorLogin = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await instructorLogin;

    await page.goto(`/instructor/courses/${course.course_id}/lessons/${lesson.lesson_id}/quiz`);
    await page.getByLabel("Quiz title").fill("Checkpoint Quiz");
    await page.getByRole("button", { name: "Create quiz" }).click();
    await expect(page.getByText("Quiz Builder")).toBeVisible();

    await page.getByRole("button", { name: "+ Add MCQ question" }).click();
    await page.getByLabel("Question text").fill("What is 2 + 2?");
    await page.getByLabel("Option A text").fill("3");
    await page.getByLabel("Option B text").fill("4");
    await page.getByLabel("Option C text").fill("5");
    await page.getByLabel("Option D text").fill("6");
    await page.getByLabel("B.").check();
    const addMcq = page.waitForResponse((r) => r.url().includes("/questions") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Save question" }).click();
    await addMcq;
    await expect(page.getByText("What is 2 + 2?")).toBeVisible();

    await page.getByRole("button", { name: "+ Add True/False question" }).click();
    await page.getByLabel("Question text").fill("The sky is blue.");
    const addTf = page.waitForResponse((r) => r.url().includes("/questions") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Save question" }).click();
    await addTf;
    await expect(page.getByText("The sky is blue.")).toBeVisible();
    await expect(page.getByText("2 questions")).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/quiz-builder.png" });
  });

  test("AC-05/AC-06: learner takes the quiz, gets an exact integer score, and multi-attempt tracks the best", async ({
    page,
    request,
  }) => {
    const { instructorToken, course, lesson } = await setupCourseWithLesson(request);

    const quizRes = await postJson(
      request,
      instructorToken,
      `/api/courses/${course.course_id}/lessons/${lesson.lesson_id}/quiz`,
      { title: "Scored Quiz" },
    );
    const quizId = quizRes.body.quiz_id;
    await postJson(request, instructorToken, `/api/quizzes/${quizId}/questions`, {
      type: "MCQ",
      text: "Pick B",
      options: ["A", "B", "C", "D"],
      correct_answer: "B",
      order: 1,
    });
    await postJson(request, instructorToken, `/api/quizzes/${quizId}/questions`, {
      type: "TRUE_FALSE",
      text: "This statement is true.",
      correct_answer: true,
      order: 2,
    });
    await updateCourseState(request, instructorToken, course.course_id, "PUBLISHED");

    const learnerEmail = uniqueEmail("quiz-learner");
    const learnerPassword = "LearnerPass123!";
    await registerLearner(request, { email: learnerEmail, password: learnerPassword, name: "Quiz Learner" });
    const learnerToken = await login(request, { email: learnerEmail, password: learnerPassword });
    await enroll(request, learnerToken, course.course_id);

    await page.goto("/login");
    await page.getByLabel("Email address").fill(learnerEmail);
    await page.getByLabel("Password").fill(learnerPassword);
    const learnerLogin = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await learnerLogin;

    await page.goto(`/quizzes/${quizId}`);
    await page.getByRole("radio", { name: "B. B" }).check();
    await page.getByRole("radio", { name: "True" }).check();
    const submitResponse = page.waitForResponse((r) => r.url().includes("/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Submit quiz" }).click();
    const submitRes = await submitResponse;
    expect(submitRes.status()).toBe(201);
    const firstBody = await submitRes.json();
    expect(firstBody.score).toBe(100);
    expect(Number.isInteger(firstBody.score)).toBe(true);
    await expect(page.getByText("100%", { exact: true })).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/quiz-taking-result.png" });

    // Second attempt: answer both incorrectly, exercising multi-attempt + best-score tracking.
    await page.goto(`/quizzes/${quizId}`);
    await page.getByRole("radio", { name: "A. A" }).check();
    await page.getByRole("radio", { name: "False" }).check();
    const secondSubmit = page.waitForResponse((r) => r.url().includes("/attempts") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Submit quiz" }).click();
    const secondRes = await secondSubmit;
    const secondBody = await secondRes.json();
    expect(secondBody.score).toBe(0);
    // Both wrong answers were revealed (AC-06): corrections must exist for both question ids.
    expect(Object.keys(secondBody.correct_answers)).toHaveLength(2);

    const bestAttempt = await getJson(
      request,
      learnerToken,
      `/api/quizzes/${quizId}/attempts?learner_id=${firstBody.learner_id}&best=true`,
    );
    expect(bestAttempt.body.items[0].score).toBe(100);
  });

  test("AC-06: a blank attempt reveals zero correct_answer entries (regression for the answer-key leak)", async ({
    request,
  }) => {
    const { instructorToken, course, lesson } = await setupCourseWithLesson(request);
    const quizRes = await postJson(
      request,
      instructorToken,
      `/api/courses/${course.course_id}/lessons/${lesson.lesson_id}/quiz`,
      { title: "Blank Quiz" },
    );
    const quizId = quizRes.body.quiz_id;
    const q1 = await postJson(request, instructorToken, `/api/quizzes/${quizId}/questions`, {
      type: "MCQ",
      text: "Q1",
      options: ["A", "B", "C", "D"],
      correct_answer: "A",
      order: 1,
    });
    const q2 = await postJson(request, instructorToken, `/api/quizzes/${quizId}/questions`, {
      type: "TRUE_FALSE",
      text: "Q2",
      correct_answer: false,
      order: 2,
    });
    await updateCourseState(request, instructorToken, course.course_id, "PUBLISHED");

    const learnerEmail = uniqueEmail("blank-learner");
    const learnerPassword = "LearnerPass123!";
    await registerLearner(request, { email: learnerEmail, password: learnerPassword, name: "Blank Learner" });
    const learnerToken = await login(request, { email: learnerEmail, password: learnerPassword });
    await enroll(request, learnerToken, course.course_id);

    const blankSubmission = await postJson(request, learnerToken, `/api/quizzes/${quizId}/attempts`, {
      answers: {},
    });
    expect(blankSubmission.status).toBe(201);
    expect(blankSubmission.body.score).toBe(0);
    expect(Object.keys(blankSubmission.body.correct_answers)).toHaveLength(0);

    // Mixed submission: one correct (q1), one wrong (q2) — the correction must appear ONLY
    // for the wrong one, never for the correct one, never for an unanswered question.
    const mixed = await postJson(request, learnerToken, `/api/quizzes/${quizId}/attempts`, {
      answers: { [q1.body.question_id]: "A", [q2.body.question_id]: true },
    });
    expect(mixed.body.score).toBe(50);
    expect(Object.keys(mixed.body.correct_answers)).toEqual([q2.body.question_id]);
    expect(mixed.body.correct_answers[q1.body.question_id]).toBeUndefined();
  });
});
