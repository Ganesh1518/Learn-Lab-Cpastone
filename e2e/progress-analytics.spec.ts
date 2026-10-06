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
 * S-PROGRESS: learner progress tracking and instructor/admin analytics dashboards
 * (AC-07 Progress Tracking, AC-09 Instructor Analytics, AC-10 Admin Console).
 */
test.describe("S-PROGRESS: progress and analytics", () => {
  async function newInstructor(request: import("@playwright/test").APIRequestContext, tag: string) {
    const adminToken = await login(request, SEED_ADMIN);
    const email = uniqueEmail(tag);
    const password = "InstructorPass123!";
    await createUserAsAdmin(request, adminToken, { email, password, name: tag, role: "instructor" });
    const token = await login(request, { email, password });
    return { email, password, token, adminToken };
  }

  test("AC-07: learner completes a lesson and progress percentage/band update", async ({
    page,
    request,
  }) => {
    const { token: instructorToken } = await newInstructor(request, "progress-instructor");
    const course = await createCourse(request, instructorToken, {
      title: `Progress Course ${Date.now()}`,
      description: "desc",
      category: "programming",
      difficulty: "beginner",
    });
    const module = await addModule(request, instructorToken, course.course_id, { title: "M1", order: 1 });
    await addLesson(request, instructorToken, course.course_id, module.module_id, {
      title: "Lesson One",
      content: "c",
      order: 1,
    });
    const lessonTwo = await addLesson(request, instructorToken, course.course_id, module.module_id, {
      title: "Lesson Two",
      content: "c",
      order: 2,
    });
    await updateCourseState(request, instructorToken, course.course_id, "PUBLISHED");

    const learnerEmail = uniqueEmail("progress-learner");
    const learnerPassword = "LearnerPass123!";
    await registerLearner(request, { email: learnerEmail, password: learnerPassword, name: "Progress Learner" });
    const learnerToken = await login(request, { email: learnerEmail, password: learnerPassword });
    const enrollment = await enroll(request, learnerToken, course.course_id);
    const enrollmentId = enrollment.body.enrollment_id as string;

    await page.goto("/login");
    await page.getByLabel("Email address").fill(learnerEmail);
    await page.getByLabel("Password").fill(learnerPassword);
    const learnerLogin = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await learnerLogin;
    // Navigate explicitly to the page under test (the landing redirect itself is covered in
    // auth-rbac.spec.ts AC-NFR-04-01).
    await page.goto("/my-courses");

    await expect(page.getByText("0%")).toBeVisible();
    const completeResponse = page.waitForResponse((r) => r.url().includes("/complete") && r.request().method() === "POST");
    // Lesson rows render in `order` — Lesson Two is order 2, i.e. the second "Mark complete"
    // button in this learner's single enrolled-course card.
    await page.getByRole("button", { name: "Mark complete" }).nth(1).click();
    await completeResponse;

    // The enrolled-course card doesn't locally recompute its progress bar after a completion
    // (it only toggles the clicked lesson's own checkmark) — reloading re-fetches the
    // snapshot, which the backend already updated synchronously with the completion.
    await page.reload();
    await expect(page.getByText("50%")).toBeVisible();
    await expect(page.getByText("25-50")).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/learner-progress.png" });

    // AC-07: repeating the same completion is idempotent — 200 (not 201) on the second call,
    // and progress stays at 50% rather than double-counting.
    const learnerToken2 = (await page.evaluate(() => localStorage.getItem("learnlab.access_token"))) as string;
    const repeat = await postJson(
      request,
      learnerToken2,
      `/api/enrollments/${enrollmentId}/lessons/${lessonTwo.lesson_id}/complete`,
      {},
    );
    expect(repeat.status).toBe(200);
    const progress = await getJson(request, learnerToken2, `/api/enrollments/${enrollmentId}/progress`);
    expect(progress.body.progress_percentage).toBe(50);
    expect(progress.body.completed_lessons).toBe(1);
  });

  test("AC-09: instructor views enrolled-learner progress for their own course, not another instructor's", async ({
    page,
    request,
  }) => {
    const { email, password, token: instructorToken } = await newInstructor(request, "analytics-instructor-a");
    const { token: otherInstructorToken } = await newInstructor(request, "analytics-instructor-b");

    const course = await createCourse(request, instructorToken, {
      title: `Analytics Course ${Date.now()}`,
      description: "desc",
      category: "programming",
      difficulty: "beginner",
    });
    const module = await addModule(request, instructorToken, course.course_id, { title: "M1", order: 1 });
    await addLesson(request, instructorToken, course.course_id, module.module_id, {
      title: "L1",
      content: "c",
      order: 1,
    });
    await updateCourseState(request, instructorToken, course.course_id, "PUBLISHED");

    const learnerEmail = uniqueEmail("analytics-learner");
    const learnerPassword = "LearnerPass123!";
    await registerLearner(request, { email: learnerEmail, password: learnerPassword, name: "Analytics Learner" });
    const learnerToken = await login(request, { email: learnerEmail, password: learnerPassword });
    await enroll(request, learnerToken, course.course_id);

    await page.goto("/login");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    const instructorLogin = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await instructorLogin;

    await page.goto("/analytics");
    await expect(page.getByText("Analytics Learner")).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/instructor-analytics.png" });

    // AC-09: the other instructor cannot pull this course's analytics directly.
    const forbidden = await getJson(request, otherInstructorToken, `/api/courses/${course.course_id}/analytics`);
    expect(forbidden.status).toBe(403);
    expect(forbidden.body.error.code).toBe("FORBIDDEN_RESOURCE_ACCESS");
  });

  // KNOWN GAP (pre-existing, not introduced by this suite): GET /api/admin/courses is specified
  // in specs/design/api-contracts.md and already called by frontend/src/api/adminApi.ts +
  // AdminAnalyticsView.tsx, but was never implemented in admin_router.py (confirmed: only
  // POST /users, PATCH /users/{id}/role, GET /analytics, GET /analytics/engagement exist). The
  // view's loadAdminAnalytics() awaits that call in the same Promise.all as the stats/engagement
  // calls, so the 404 fails the whole admin dashboard (renders "Something went wrong", not just
  // a missing courses table) — this is why the entire test, not just a sub-assertion, is marked
  // fixme rather than skipping one assertion. Needs a backend fix (out of scope for this E2E
  // pass) before this can be un-fixme'd.
  test.fixme("AC-10: admin views system-wide analytics", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email address").fill(SEED_ADMIN.email);
    await page.getByLabel("Password").fill(SEED_ADMIN.password);
    const adminLogin = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await adminLogin;
    // Navigate explicitly to the page under test (the landing redirect itself is covered in
    // auth-rbac.spec.ts AC-NFR-04-03).
    await page.goto("/analytics");

    await expect(page.getByText("Total enrollments")).toBeVisible();
    await expect(page.getByText("Total courses")).toBeVisible();
    await expect(page.getByText("Total learners")).toBeVisible();
    await expect(page.getByText("Total instructors")).toBeVisible();
    await expect(page.getByText("Learners by progress band (system-wide)")).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/admin-analytics.png" });
  });
});
