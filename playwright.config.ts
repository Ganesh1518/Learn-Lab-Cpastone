import path from "node:path";
import { fileURLToPath } from "node:url";

import { defineConfig, devices } from "@playwright/test";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendDir = path.join(__dirname, "frontend");

export default defineConfig({
  testDir: "./e2e",
  // A single shared SQLite file backs every test; running fully parallel workers against it
  // risks "database is locked" writer contention and cross-test interference on the login
  // rate limiter (keyed by email+IP, not per-test). Serial, single-worker execution trades
  // suite speed for determinism — each spec file still registers its own unique-email users
  // so individual test cases stay independent within that single worker.
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  timeout: 30_000,
  reporter: [["html", { outputFolder: "playwright-report", open: "never" }], ["list"]],
  use: {
    baseURL: "http://localhost:3000",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      // Resets the DB, migrates, seeds the admin, then execs uvicorn — see the script comment
      // for why this is one sequential step rather than a separate Playwright globalSetup.
      command: "./e2e/scripts/start-backend.sh",
      cwd: __dirname,
      url: "http://localhost:8000/health",
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: "npm run dev -- --port 3000 --strictPort",
      cwd: frontendDir,
      url: "http://localhost:3000",
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
});
