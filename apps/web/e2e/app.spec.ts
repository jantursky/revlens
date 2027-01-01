import { expect, test, type Page } from '@playwright/test'

const HEAD = /tightening torque of the cylinder head bolts/

async function askHead(page: Page, date: string) {
  await page.goto('/')
  await page.getByLabel('Machine model').selectOption('VH-200')
  const sample = page.getByLabel('Sample question')
  await sample.selectOption((await sample.locator('option', { hasText: HEAD }).getAttribute('value'))!)
  await page.getByLabel('Date of the work').fill(date)
}

test('the same question has another answer on another date', async ({ page }) => {
  await askHead(page, '2024-03-01')
  await expect(page.getByTestId('answer')).toHaveText('45 Nm')

  await page.getByLabel('Date of the work').fill('2026-03-01')

  await expect(page.getByTestId('answer')).toHaveText('52 Nm')
  await expect(page.getByTestId('recorded')).toBeVisible()
})

test('a citation is shown on its page', async ({ page }) => {
  await askHead(page, '2026-03-01')
  await expect(page.getByTestId('answer')).toHaveText('52 Nm')

  await page.getByRole('button', { name: 'Show on page' }).first().click()

  await expect(page.getByRole('img', { name: /MM-VH200-B/ })).toHaveJSProperty('complete', true)
  await expect(page.getByTestId('highlight')).toBeVisible()
})

test('the date slider moves with the keyboard and the history names documents', async ({ page }) => {
  await askHead(page, '2026-03-01')
  const slider = page.getByRole('slider', { name: 'Date slider' })

  await slider.press('Home')

  await expect(slider).not.toHaveAttribute('aria-valuetext', '2026-03-01')
  await page.getByRole('button', { name: /changed by SB-VH200-01/ }).click()
  await expect(page.getByTestId('answer')).toHaveText('52 Nm')
})

test('a question without a recording says so', async ({ page }) => {
  await page.goto('/')

  await page.getByLabel('Or type a question').fill('What colour is the press?')
  await page.getByRole('button', { name: 'Ask', exact: true }).click()

  await expect(page.getByRole('alert').first()).toContainText('no recorded result')
})

test('an incomplete machine shows an empty state', async ({ page }) => {
  await page.goto('/')

  await page.getByLabel('Serial number').fill('')

  await expect(page.getByText('Enter a serial number and a date')).toBeVisible()
})

test('changed values are highlighted next to both pages', async ({ page }) => {
  await page.goto('/#/compare')
  await page.getByLabel('Machine model').selectOption('VH-200')

  await page.getByLabel('Documents').selectOption('MM-VH200-A against MM-VH200-B')

  await expect(page.locator('mark', { hasText: '45 Nm' })).toBeVisible()
  await expect(page.locator('mark', { hasText: '52 Nm' })).toBeVisible()
  await expect(page.getByTestId('highlight')).toHaveCount(2)
})

test('a finding can be filtered, decided and undone', async ({ page }) => {
  await page.goto('/#/findings')
  await page.getByLabel('Kind').selectOption('conflict')
  const first = page.getByTestId('finding').first()

  await first.getByRole('button', { name: 'Dismiss' }).click()
  await expect(first).toContainText('You dismissed this.')
  await first.getByRole('button', { name: 'Undo' }).click()

  await expect(first).toContainText('Not decided.')
})

test('the timeline lists what a document invalidated', async ({ page }) => {
  await page.goto('/#/timeline')
  await page.getByLabel('Machine model').selectOption('VH-200')
  const entry = page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: /MM-VH200-B/ }) })

  await entry.getByRole('button', { name: 'What did this document change?' }).click()

  await expect(entry).toContainText(/invalidated|None of the/)
})

test('the pipeline page shows stages and benchmark numbers', async ({ page }) => {
  await page.goto('/#/pipeline')

  await expect(page.getByRole('rowheader', { name: 'read PDFs' })).toBeVisible()
  await expect(page.getByRole('rowheader', { name: 'Revlens' }).first()).toBeVisible()
})

test('the theme follows the system and remembers a choice', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.goto('/')
  await expect(page.locator('html')).toHaveClass(/dark/)

  await page.getByRole('button', { name: 'Light theme' }).click()
  await page.reload()

  await expect(page.locator('html')).not.toHaveClass(/dark/)
  await expect(page.getByRole('button', { name: 'Light theme' })).toHaveAttribute('aria-pressed', 'true')
})

for (const name of ['ask', 'compare', 'findings', 'timeline', 'pipeline']) {
  test(`the ${name} page does not scroll sideways`, async ({ page }) => {
    await page.goto(`/#/${name}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await page.waitForLoadState('networkidle')

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)

    expect(overflow).toBeLessThanOrEqual(0)
  })
}

test('a link opens the same machine and date', async ({ page }) => {
  await page.goto('/#/ask?model=VH-200&serial=42&date=2024-03-01')

  await expect(page.getByLabel('Machine model')).toHaveValue('VH-200')
  await expect(page.getByLabel('Serial number')).toHaveValue('42')
  await expect(page.getByLabel('Date of the work')).toHaveValue('2024-03-01')
})

test('the install command and the prompt can be copied', async ({ page }) => {
  // Only some browsers let a test read the real clipboard, so the write is captured.
  await page.addInitScript(() => {
    const copied: string[] = []
    Object.assign(window, { copied })
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: async (text: string) => void copied.push(text) },
    })
  })
  await page.goto('/')

  await page.getByRole('button', { name: 'Copy the install command' }).click()
  await page.getByRole('button', { name: 'Copy a prompt for an AI assistant' }).click()

  const copied = await page.evaluate(() => (window as unknown as { copied: string[] }).copied)
  expect(copied[0]).toBe('pip install revlens')
  expect(copied[1]).toContain('/llms.txt')
})

test('search engines find the description without running scripts', async ({ request }) => {
  const html = await (await request.get('/')).text()

  expect(html).toContain('<link rel="canonical"')
  expect(html).toContain('SoftwareSourceCode')
  expect(html).toContain('pip install revlens')
})

test('an answer that is being replaced cannot be used', async ({ page }) => {
  await askHead(page, '2026-03-01')
  await expect(page.getByTestId('answer')).toHaveText('52 Nm')
  let release = () => {}
  const held = new Promise<void>((resolve) => (release = resolve))
  await page.route(/\/(api\/ask|data\/answers)/, async (route) => {
    await held
    await route.continue()
  })

  await page.getByLabel('Machine model').selectOption('TC-40')

  await expect(page.getByTestId('answer')).toBeHidden()
  release()
})

test('a link opened in the same tab shows what it names', async ({ page }) => {
  await askHead(page, '2024-03-01')
  await expect(page.getByTestId('answer')).toHaveText('45 Nm')

  await page.evaluate(() => (location.hash = location.hash.replace('date=2024-03-01', 'date=2026-03-01')))

  await expect(page.getByTestId('answer')).toHaveText('52 Nm')
  await expect(page.getByLabel('Date of the work')).toHaveValue('2026-03-01')
})
