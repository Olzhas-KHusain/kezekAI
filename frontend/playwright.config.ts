import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: process.env.WEB_URL || 'http://localhost:5173',
    launchOptions: { executablePath: process.env.PW_EXECUTABLE },
  },
})
