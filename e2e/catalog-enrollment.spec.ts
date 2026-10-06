import { expect, test } from "@playwright/test";

import {
  addLesson,
  addModule,
  createCourse,
  createUserAsAdmin,
  enroll,
  login,
  registerLearner,
  updateCourseState,
} from "./fixtures/api";
import { SEED_ADMIN, uniqueEmail } from "./fixtures/constants";

/**
 * S-CATALOG: browse/search/filter/paginate the catalog and enroll (AC-01 Enrollment,
 * course-visibility rules from AC-04/AC-08).
 */
test.describe("S-CATALOG: catalog browsing and enrollment", () => {
  async function setupInstructorToken(request: import("@playwright/test").APIRequestContext) {
    const adminToken = await login(request, SEED_ADMIN);
    const email = uniqueEmail("catalog-instructor");
    await createUserAsAdmin(request, adminToken, {
      email,
      password: "InstructorPass123!",
      name: "Catalog Instructor",
      role: "instructor",
    });
    const instructorToken = await login(request, { email, password: "InstructorPass123!" });
    return instructorToken;
  }

  async function publishCourse(
    request: import("@playwright/test").APIRequestContext,
    instructorToken: string,
    overrides: { title: string; category: string; difficulty: string },
  ) {
    const course = await createCourse(request, instructorToken, {
      title: overrides.title,
      description: "A published test course.",
      category: overrides.category,
      difficulty: overrides.difficulty,
    });
    const module = await addModule(request, instructorToken, course.course_id, {
      title: "M1",
      order: 1,
    });
    await addLesson(request, instructorToken, course.course_id, module.module_id, {
      title: "L1",
      content: "content",
      order: 1,
    });
    await updateCourseState(request, instructorToken, course.course_id, "PUBLISHED");
    return course.course_id;
  }

  test("AC-03: search and filter the catalog by keyword, category, and difficulty", async ({
    page,
    request,
  }) => {
    const instructorToken = await setupInstructorToken(request);
    const uniqueTag = Date.now();
    await publishCourse(request, instructorToken, {
      title: `Python Basics ${uniqueTag}`,
      category: "programming",
      difficulty: "beginner",
    });
    await publishCourse(request, instructorToken, {
      title: `Design Foundations ${uniqueTag}`,
      category: "design",
      difficulty: "advanced",
    });

    await page.goto("/catalog");
    await page.getByLabel("Search title or keyword").fill(`Python Basics ${uniqueTag}`);
    await page.getByRole("button", { name: "Search" }).click();
    await expect(page.getByText(`Python Basics ${uniqueTag}`)).toBeVisible();
    await expect(page.getByText(`Design Foundations ${uniqueTag}`)).not.toBeVisible();

    await page.getByLabel("Search title or keyword").fill("");
    await page.getByLabel("Category").selectOption("design");
    await page.getByRole("button", { name: "Search" }).click();
    await expect(page.getByText(`Design Foundations ${uniqueTag}`)).toBeVisible();
    await expect(page.getByText(`Python Basics ${uniqueTag}`)).not.toBeVisible();

    await page.getByLabel("Category").selectOption("");
    await page.getByLabel("Difficulty").selectOption("advanced");
    await page.getByRole("button", { name: "Search" }).click();
    await expect(page.getByText(`Design Foundations ${uniqueTag}`)).toBeVisible();
    await expect(page.getByText(`Python Basics ${uniqueTag}`)).not.toBeVisible();
  });

  test("AC-03: pagination shows the correct page and total count", async ({ page, request }) => {
    const instructorToken = await setupInstructorToken(request);
    const tag = `pg-${Date.now()}`;
    for (let i = 0; i < 12; i++) {
      await publishCourse(request, instructorToken, {
        title: `${tag} Course ${i}`,
        category: "programming",
        difficulty: "beginner",
      });
    }

    await page.goto("/catalog");
    await page.getByLabel("Search title or keyword").fill(tag);
    await page.getByRole("button", { name: "Search" }).click();
    await expect(page.getByText(/Page 1 of 2/)).toBeVisible();

    await page.getByRole("button", { name: "Next →" }).click();
    await expect(page.getByText(/Page 2 of 2/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Next →" })).toBeDisabled();
  });

  test("AC-04/AC-01: a DRAFT course never appears in the catalog and cannot be enrolled into", async ({
    page,
    request,
  }) => {
    const adminToken = await login(request, SEED_ADMIN);
    const instructorEmail = uniqueEmail("draft-instructor");
    await createUserAsAdmin(request, adminToken, {
      email: instructorEmail,
      password: "InstructorPass123!",
      name: "Draft Instructor",
      role: "instructor",
    });
    const instructorToken = await login(request, {
      email: instructorEmail,
      password: "InstructorPass123!",
    });
    const draftTitle = `Draft Only ${Date.now()}`;
    const draftCourse = await createCourse(request, instructorToken, {
      title: draftTitle,
      description: "never published",
      category: "programming",
      difficulty: "beginner",
    });

    await page.goto("/catalog");
    await page.getByLabel("Search title or keyword").fill(draftTitle);
    await page.getByRole("button", { name: "Search" }).click();
    await expect(page.getByText("No courses match your filters")).toBeVisible();

    const learnerEmail = uniqueEmail("draft-learner");
    await registerLearner(request, {
      email: learnerEmail,
      password: "LearnerPass123!",
      name: "Draft Learner",
    });
    const learnerToken = await login(request, { email: learnerEmail, password: "LearnerPass123!" });
    const result = await enroll(request, learnerToken, draftCourse.course_id);
    expect(result.status).toBe(409);
    expect(result.body.error?.code).toBe("ENROLLMENT_NOT_ALLOWED");
  });

  test("AC-01: learner enrolls via the UI and duplicate enrollment is rejected", async ({
    page,
    request,
  }) => {
    const instructorToken = await setupInstructorToken(request);
    const courseId = await publishCourse(request, instructorToken, {
      title: `Enroll Me ${Date.now()}`,
      category: "programming",
      difficulty: "beginner",
    });

    const learnerEmail = uniqueEmail("enroll-learner");
    const learnerPassword = "LearnerPass123!";
    await page.goto("/register");
    await page.getByLabel("Full name").fill("Ella Enroller");
    await page.getByLabel("Email address").fill(learnerEmail);
    await page.getByLabel("Password").fill(learnerPassword);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL("/login");
    await page.getByLabel("Email address").fill(learnerEmail);
    await page.getByLabel("Password").fill(learnerPassword);
    const learnerLogin = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    await learnerLogin;
    // Navigate explicitly to the course detail page under test (the landing-page redirect
    // itself is covered in auth-rbac.spec.ts AC-NFR-04-01).
    await page.goto(`/catalog/${courseId}`);
    const enrollResponse = page.waitForResponse((r) => r.url().includes("/api/enrollments") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Enroll in this course" }).click();
    const res = await enrollResponse;
    expect(res.status()).toBe(201);
    await expect(page.getByText("✓ Enrolled")).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/enrollment-success.png" });

    const learnerToken = (await page.evaluate(() => localStorage.getItem("learnlab.access_token"))) as string;
    const duplicate = await enroll(request, learnerToken, courseId);
    expect(duplicate.status).toBe(409);
    expect(duplicate.body.error?.code).toBe("DUPLICATE_ENROLLMENT");
  });
});
