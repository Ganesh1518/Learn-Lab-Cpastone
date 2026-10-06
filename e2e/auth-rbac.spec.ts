import { expect, test } from "@playwright/test";

import {
  createUserAsAdmin,
  login,
  postJson,
  registerLearner,
} from "./fixtures/api";
import { SEED_ADMIN, uniqueEmail } from "./fixtures/constants";

/**
 * S-AUTH: Registration/login + RBAC (NFR-04).
 */
test.describe("S-AUTH: registration, login, and role-based routing", () => {
  test("AC-NFR-04-01: learner can register and log in, lands on /my-courses", async ({ page }) => {
    const email = uniqueEmail("learner");
    const password = "LearnerPass123!";

    await page.goto("/register");
    await page.getByLabel("Full name").fill("Lara Learner");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Create account" }).click();

    await expect(page).toHaveURL("/login");

    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    const loginResponse = page.waitForResponse((r) => r.url().includes("/api/auth/login") && r.request().method() === "POST");
    await page.getByRole("button", { name: "Log in" }).click();
    const response = await loginResponse;
    expect(response.status()).toBe(200);

    await expect(page).toHaveURL("/my-courses");
    await expect(page.getByText("learner", { exact: true })).toBeVisible();
    await page.screenshot({ path: "e2e/screenshots/auth-learner-login.png" });
  });

  test("AC-NFR-04-02: instructor logs in and lands on /instructor/courses", async ({
    page,
    request,
  }) => {
    const adminToken = await login(request, SEED_ADMIN);
    const email = uniqueEmail("instructor");
    const password = "InstructorPass123!";
    await createUserAsAdmin(request, adminToken, {
      email,
      password,
      name: "Ivy Instructor",
      role: "instructor",
    });

    await page.goto("/login");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Log in" }).click();

    await expect(page).toHaveURL("/instructor/courses");
    await expect(page.getByRole("heading", { name: "My Courses" })).toBeVisible();
  });

  test("AC-NFR-04-03: admin logs in and lands on /analytics", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email address").fill(SEED_ADMIN.email);
    await page.getByLabel("Password").fill(SEED_ADMIN.password);
    await page.getByRole("button", { name: "Log in" }).click();

    await expect(page).toHaveURL("/analytics");
    await expect(page.getByRole("heading", { name: "System Analytics" })).toBeVisible();
  });

  test("AC-NFR-04-04: learner is redirected away from an instructor-only route (client-side)", async ({
    page,
  }) => {
    const email = uniqueEmail("learner-rbac");
    const password = "LearnerPass123!";
    await page.goto("/register");
    await page.getByLabel("Full name").fill("Rory RBAC");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL("/login");

    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill(password);
    const loginResponse = page.waitForResponse(
      (r) => r.url().includes("/api/auth/login") && r.request().method() === "POST",
    );
    await page.getByRole("button", { name: "Log in" }).click();
    await loginResponse;
    // Navigate explicitly — the post-login landing redirect itself is covered in AC-NFR-04-01;
    // this test is only about the instructor-route guard.
    await page.goto("/my-courses");
    await expect(page.getByRole("heading", { name: "My Courses" })).toBeVisible();

    await page.goto("/instructor/courses");
    await expect(page).toHaveURL("/catalog");
  });

  test("AC-NFR-04-05: backend rejects a learner's direct attempt to create a course (403)", async ({
    request,
  }) => {
    const email = uniqueEmail("learner-api-rbac");
    const password = "LearnerPass123!";
    await registerLearner(request, { email, password, name: "Lou Learner" });
    const learnerToken = await login(request, { email, password });

    const result = await postJson(request, learnerToken, "/api/courses", {
      title: "Should not be created",
      description: "desc",
      category: "programming",
      difficulty: "beginner",
    });

    expect(result.status).toBe(403);
    expect(result.body.error.code).toBe("FORBIDDEN_RESOURCE_ACCESS");
  });

  test("AC-NFR-04-06: unauthenticated request without a bearer token is rejected (401)", async ({
    request,
  }) => {
    const result = await postJson(request, null, "/api/courses", {
      title: "No auth",
      description: "desc",
      category: "programming",
      difficulty: "beginner",
    });
    expect(result.status).toBe(401);
    expect(result.body.error.code).toBe("UNAUTHENTICATED");
  });
});
