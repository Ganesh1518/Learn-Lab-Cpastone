import { expect, test } from "@playwright/test";

import { getJson, login, postJson, registerLearner } from "./fixtures/api";
import { uniqueEmail } from "./fixtures/constants";

/**
 * S-NEGATIVE: error paths that don't belong to a single happy-path story — invalid login,
 * duplicate registration, 404s, and the login rate limiter (NFR-04 auth hardening).
 */
test.describe("S-NEGATIVE: error and edge-case paths", () => {
  test("invalid login shows an error and stays on /login", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email address").fill(uniqueEmail("nonexistent"));
    await page.getByLabel("Password").fill("WrongPassword123!");
    await page.getByRole("button", { name: "Log in" }).click();
    await expect(page.getByText("Invalid email or password")).toBeVisible();
    await expect(page).toHaveURL("/login");
  });

  test("duplicate email registration is rejected with a field-level error", async ({ page, request }) => {
    const email = uniqueEmail("dup");
    await registerLearner(request, { email, password: "FirstPass123!", name: "First User" });

    await page.goto("/register");
    await page.getByLabel("Full name").fill("Second User");
    await page.getByLabel("Email address").fill(email);
    await page.getByLabel("Password").fill("SecondPass123!");
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByText("Email is already registered")).toBeVisible();
    await expect(page).toHaveURL("/register");
  });

  test("registering with an invalid email format is rejected", async ({ request }) => {
    const result = await postJson(request, null, "/api/auth/register", {
      email: "not-an-email",
      password: "ValidPass123!",
      name: "Someone",
    });
    expect(result.status).toBe(400);
    expect(result.body.error.code).toBe("INVALID_EMAIL_FORMAT");
  });

  test("registering with a too-short password is rejected", async ({ request }) => {
    const result = await postJson(request, null, "/api/auth/register", {
      email: uniqueEmail("shortpw"),
      password: "short1",
      name: "Someone",
    });
    expect(result.status).toBe(400);
    expect(result.body.error.code).toBe("PASSWORD_TOO_SHORT");
  });

  test("fetching a nonexistent course returns 404", async ({ request }) => {
    const email = uniqueEmail("notfound-learner");
    await registerLearner(request, { email, password: "LearnerPass123!", name: "NotFound Learner" });
    const token = await login(request, { email, password: "LearnerPass123!" });
    const result = await getJson(request, token, "/api/courses/00000000-0000-0000-0000-000000000000");
    expect(result.status).toBe(404);
    expect(result.body.error.code).toBe("COURSE_NOT_FOUND");
  });

  test("6 consecutive failed logins for the same account trigger 429 RATE_LIMITED", async ({ request }) => {
    const email = uniqueEmail("ratelimited");
    await registerLearner(request, { email, password: "CorrectPass123!", name: "Rate Limited" });

    let lastStatus = 0;
    let lastCode: string | undefined;
    for (let i = 0; i < 6; i++) {
      const attempt = await postJson(request, null, "/api/auth/login", {
        email,
        password: "WrongPassword!",
      });
      lastStatus = attempt.status;
      lastCode = attempt.body.error?.code;
    }

    expect(lastStatus).toBe(429);
    expect(lastCode).toBe("RATE_LIMITED");
  });
});
