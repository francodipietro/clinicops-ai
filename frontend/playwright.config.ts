import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 90_000,
  expect: { timeout: 30_000 },
  use: { baseURL: "http://127.0.0.1:15173", ...devices["Desktop Chrome"] },
  globalSetup: "./tests/e2e-setup.ts",
});
