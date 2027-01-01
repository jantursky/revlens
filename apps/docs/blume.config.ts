import { defineConfig } from 'blume'

export default defineConfig({
  title: 'Revlens',
  description:
    'A Python library that answers maintenance questions from machine manuals using only the revision valid for a given machine and date.',
  logo: { image: '/logo.svg', text: 'Revlens' },
  github: { owner: 'jantursky', repo: 'revlens' },
  theme: { accent: { light: '#160f0c', dark: '#f4f1ee' }, radius: 'lg', mode: 'system' },
  deployment: { site: process.env.DOCS_URL ?? 'https://revlens-docs.vercel.app' },
})
