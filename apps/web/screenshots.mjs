// README screenshots of the demo, light and dark. Needs the demo running: `bun run screenshots`.
import { chromium } from '@playwright/test'
import { fileURLToPath } from 'node:url'

const base = process.env.DEMO_URL ?? 'http://127.0.0.1:8000'
const assets = fileURLToPath(new URL('../../.github/assets/', import.meta.url))
const views = {
  ask: '#/ask?model=VH-200&serial=1000&date=2026-01-10',
  compare: '#/compare?model=VH-200',
}

const browser = await chromium.launch()
for (const scheme of ['light', 'dark']) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, colorScheme: scheme })
  for (const [name, hash] of Object.entries(views)) {
    await page.goto(`${base}/${hash}`)
    await page.waitForLoadState('networkidle')
    await page.getByRole('heading', { level: 1 }).waitFor()
    await page.screenshot({ path: `${assets}${name}-${scheme}.png` })
  }
  await page.close()
}
const social = await browser.newPage({ viewport: { width: 1200, height: 630 } })
await social.goto(`${base}/${views.ask}`)
await social.waitForLoadState('networkidle')
await social.screenshot({ path: fileURLToPath(new URL('./public/og.png', import.meta.url)) })
await browser.close()
