import { defineConfig } from '@playwright/test'
if (process.env.E2E_ALLOW_FIXTURES !== '1') {
  throw new Error('Run fixture E2E only against an isolated test deployment; set E2E_ALLOW_FIXTURES=1 explicitly.')
}
export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: process.env.WEB_URL || 'http://localhost:5173',
    launchOptions: { executablePath: process.env.PW_EXECUTABLE },
  },
})
