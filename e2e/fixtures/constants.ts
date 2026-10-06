export const SEED_ADMIN = {
  email: "e2e-seed-admin@learnlab.test",
  password: "SeedAdmin123!",
  name: "E2E Seed Admin",
};

export const API_BASE_URL = "http://localhost:8000";

export function uniqueEmail(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.floor(Math.random() * 1_000_000)}@learnlab.test`;
}
