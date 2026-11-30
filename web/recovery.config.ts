import { defineConfig, devices } from '@playwright/test';
export default defineConfig({
  testDir: 'tests', testMatch: 'recovery.spec.ts', workers: 1,
  outputDir: '.next/recovery-results',
  timeout: 90_000,
  use: { ...devices['Desktop Chrome'], baseURL: 'http://127.0.0.1:18770',
    launchOptions: process.env.PLAYWRIGHT_CHROME ? { executablePath: process.env.PLAYWRIGHT_CHROME } : {} },
});
