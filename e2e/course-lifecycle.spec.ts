import { expect, test } from "@playwright/test";

import { addLesson, createUserAsAdmin, getJson, login, postJson, updateCourseState } from "./fixtures/api";
import { SEED_ADMIN, uniqueEmail } from "./fixtures/constants";

/**
 * S-COURSE: course creation, modules/lessons, and lifecycle transitions
 * (AC-02 Course Creation, AC-03 Content Authoring, AC-04 Publication, AC-08 State Machine).
 */
test.describe("S-COURSE: course authoring and lifecycle", () => {
  async function loginAsNewInstructor(page: import("@playwright/test").Page, request: import("@playwright/test").APIRequestContext) {
    const adminToken = await login(request, SEED_ADMIN);
    const email = uniqueEmail("instructor-course");
    const password = "InstructorPass123!";
    await createUserAsAdmin(request, adminToken, {
      email,
      password,
      name: "Course Instructor",
      role: "instructor",
    });
    await page.goto("/login");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    const loginResponse = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await loginResponse;
    // Navigate explicitly — the post-login landing redirect itself is covered in
    // auth-rbac.spec.ts AC-NFR-04-02; this spec is about course authoring, not the redirect.
    await page.goto("/instructor/courses");
    await expect(page.getByRole("heading", { name: "My Courses" })).toBeVisible();
    return { email, password, adminToken };
  }

  test("AC-02/03/04/08: create course, add module+lesson, publish guard, publish, and lifecycle rules", async ({
    page,
    request,
  }) => {
    const { adminToken } = await loginAsNewInstructor(page, request);
    const courseTitle = `Intro to Testing ${Date.now()}`;

    await page.getByRole("button", { name: "+ New Course" }).first().click();
    await page.getByLabel("Title").fill(courseTitle);
    await page.getByLabel("Description").fill("A course about testing.");
    await page.getByLabel("Category").fill("programming");
    await page.getByLabel("Difficulty").selectOption("beginner");
    const createResponse = page.waitForResponse((r) => r.url().includes("/api/courses") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Create course" }).click();
    await createResponse;

    await expect(page.getByText(courseTitle)).toBeVisible();
    await page.getByRole("link", { name: "Publish & lifecycle" }).click();
    await expect(page.getByRole("heading", { name: "Course Lifecycle" })).toBeVisible();

    // AC-04/AC-08: publishing a course with zero modules/lessons must be rejected.
    await page.getByRole("button", { name: "Publish", exact: true }).click();
    await expect(page.getByText(/must have at least one module/i)).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/course-publish-guard.png" });

    await page.locator("main").getByRole("link", { name: "My Courses" }).click();
    await page.getByRole("link", { name: "Manage content" }).click();
    await expect(page.getByRole("heading", { name: courseTitle })).toBeVisible();

    await page.getByRole("button", { name: "+ Add module" }).click();
    await page.getByLabel("Module title").fill("Module 1");
    const moduleResponse = page.waitForResponse((r) => r.url().includes("/modules") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Save module" }).click();
    await moduleResponse;
    await expect(page.getByText("1. Module 1")).toBeVisible();

    await page.getByRole("button", { name: "+ Add lesson" }).click();
    await page.getByLabel("Lesson title").fill("Lesson 1");
    await page.getByLabel("Content").fill("Welcome to the course.");
    const lessonResponse = page.waitForResponse((r) => r.url().includes("/lessons") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Save lesson" }).click();
    await lessonResponse;
    await expect(page.getByText("1. Lesson 1")).toBeVisible();

    await page.locator("main").getByRole("link", { name: "My Courses" }).click();
    await page.getByRole("link", { name: "Publish & lifecycle" }).click();

    // AC-04/AC-08: now publishable.
    const publishResponse = page.waitForResponse((r) => r.url().includes("/state") && r.request().method() === "PATCH");
    await page.getByRole("button", { name: "Publish", exact: true }).click();
    const pubRes = await publishResponse;
    expect(pubRes.status()).toBe(200);
    // "PUBLISHED" also appears as a pipeline step label further down the page; the current-state
    // badge renders first in DOM order, so .first() targets that one specifically.
    await expect(page.getByText("PUBLISHED").first()).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/course-published.png" });

    // AC-08: an instructor cannot unpublish their own published course — the UI disables it...
    const unpublishButton = page.getByRole("button", { name: "Unpublish" });
    await expect(unpublishButton).toBeDisabled();

    // ...and the backend independently rejects it even if called directly.
    const courseUrl = page.url();
    const courseId = courseUrl.split("/courses/")[1].split("/")[0];
    const instructorStorage = await page.evaluate(() => localStorage.getItem("learnlab.access_token"));
    const rejected = await updateCourseState(request, instructorStorage as string, courseId, "UNPUBLISHED");
    expect(rejected.status).toBe(403);
    expect((rejected.body as { error: { code: string } }).error.code).toBe("FORBIDDEN_RESOURCE_ACCESS");

    // AC-08: an admin CAN unpublish it.
    const adminUnpublish = await updateCourseState(request, adminToken, courseId, "UNPUBLISHED");
    expect(adminUnpublish.status).toBe(200);
    expect((adminUnpublish.body as { state: string }).state).toBe("UNPUBLISHED");

    await page.reload();
    await expect(page.getByText("UNPUBLISHED").first()).toBeVisible();
  });

  test("AC-03: cannot add a module to a published course (COURSE_NOT_EDITABLE)", async ({
    page,
    request,
  }) => {
    const { adminToken } = await loginAsNewInstructor(page, request);
    const courseTitle = `Locked Course ${Date.now()}`;

    await page.getByRole("button", { name: "+ New Course" }).first().click();
    await page.getByLabel("Title").fill(courseTitle);
    await page.getByLabel("Description").fill("desc");
    await page.getByLabel("Category").fill("design");
    await page.getByRole("button", { name: "Create course" }).click();
    await expect(page.getByText(courseTitle)).toBeVisible();

    await page.getByRole("link", { name: "Manage content" }).click();
    const courseId = page.url().split("/courses/")[1].split("/")[0];
    const instructorToken = (await page.evaluate(() => localStorage.getItem("learnlab.access_token"))) as string;

    await page.getByRole("button", { name: "+ Add module" }).click();
    await page.getByLabel("Module title").fill("M1");
    await page.getByRole("button", { name: "Save module" }).click();
    await expect(page.getByText("1. M1")).toBeVisible();

    // Add a lesson via API (setup only) then publish via API (setup only) so we can assert the
    // *editing guard* itself, which is the behavior under test here.
    const modules = await getJson(request, instructorToken, `/api/courses/${courseId}/modules`);
    const moduleId = modules.body.items[0].module_id;
    await addLesson(request, instructorToken, courseId, moduleId, {
      title: "L1",
      content: "content",
      order: 1,
    });
    await updateCourseState(request, instructorToken, courseId, "PUBLISHED");

    const guarded = await postJson(request, instructorToken, `/api/courses/${courseId}/modules`, {
      title: "Too late",
      order: 2,
    });
    expect(guarded.status).toBe(409);
    expect(guarded.body.error.code).toBe("COURSE_NOT_EDITABLE");
  });
});
