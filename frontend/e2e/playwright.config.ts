import { defineConfig } from '@playwright/test';

// Read-only against live by default. Point E2E_BASE_URL at staging or local to change that.
const baseURL = process.env.E2E_BASE_URL || 'https://edu.usamif.com';

export default defineConfig({
  testDir: '.',
  testMatch: /.*\.spec\.ts$/,
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1, // one login at a time keeps the live login rate limit happy
  retries: 1,
  reporter: [['list']],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
});
