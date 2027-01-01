import { defineConfig, devices } from '@playwright/test'

const PORT = 8765
// The same tests run against the API and against the hosted demo's files.
const STATIC = process.env.E2E_STATIC === '1'

export default defineConfig({
  testDir: 'e2e',
  // The tests share one server and its review decisions.
  workers: 1,
  timeout: 15_000,
  use: { baseURL: `http://127.0.0.1:${PORT}` },
  webServer: {
    command: STATIC
      ? `../../scripts/build-site.sh && bunx vite preview --outDir dist-site --host 127.0.0.1 --port ${PORT} --strictPort`
      : 'bun run build && cd ../.. && uv run python -m revlens_api.serve',
    url: `http://127.0.0.1:${PORT}`,
    env: { PORT: String(PORT), REVLENS_DEMO: 'demo', REVLENS_WEB: 'apps/web/dist' },
    reuseExistingServer: false,
    timeout: 120_000,
  },
  projects: [
    { name: 'chromium', use: devices['Desktop Chrome'] },
    { name: 'firefox', use: devices['Desktop Firefox'] },
    { name: 'webkit', use: devices['Desktop Safari'] },
    { name: 'mobile', use: devices['Pixel 7'] },
  ],
})
