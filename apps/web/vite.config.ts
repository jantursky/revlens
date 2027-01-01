import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'

const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')) as {
  version: string
}
const site = process.env.SITE_URL ?? 'https://revlens-two.vercel.app'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      // Crawlers read the page without running scripts, so these are written into the HTML.
      name: 'revlens-page-values',
      transformIndexHtml: (html) => html.replaceAll('%SITE%', site).replaceAll('%VERSION%', version),
    },
  ],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { include: ['src/**/*.test.ts'] },
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
