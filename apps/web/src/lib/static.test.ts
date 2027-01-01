import { beforeEach, describe, expect, it } from 'vitest'
import { createStaticApi, latest } from './static'

const files: Record<string, unknown> = {
  'meta.json': {
    finding_days: ['2025-01-01', '2026-01-01'],
    machines: [{ model: 'M', serials: [[1, 99], [100, null]], questions: ['q'] }],
  },
  'answers/M.json': {
    days: ['2023-12-31', '2024-01-01'],
    answers: { 'q|1|2023-12-31': { status: 'not_found' }, 'q|100|2024-01-01': { status: 'answered' } },
  },
  'findings/2025-01-01.json': [{ id: 'a' }],
}

function memory() {
  const values = new Map<string, string>()
  return {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => void values.set(key, value),
  }
}

describe('static demo', () => {
  let api: ReturnType<typeof createStaticApi>

  beforeEach(() => {
    api = createStaticApi(async (path) => files[path], memory())
  })

  it('takes the latest entry that is not after the value, else the first', () => {
    expect(latest([1, 100], 150)).toBe(100)
    expect(latest(['2024-01-01', '2025-01-01'], '2024-06-01')).toBe('2024-01-01')
    expect(latest(['2024-01-01'], '2000-01-01')).toBe('2024-01-01')
  })

  it('finds the stored answer for the serial range and the date', async () => {
    expect((await api.ask('q', { model: 'M', serial: 500 }, '2026-05-05')).status).toBe('answered')
    expect((await api.ask('q', { model: 'M', serial: 5 }, '2000-01-01')).status).toBe('not_found')
  })

  it('says when a question was not computed', async () => {
    await expect(api.ask('other', { model: 'M', serial: 1 }, '2026-01-01')).rejects.toMatchObject({
      code: 'no_recording',
    })
  })

  it('keeps decisions in the browser and undoes them one by one', async () => {
    await api.decide('a', '2025-06-01', 'confirmed', '')
    await api.decide('a', '2025-06-01', 'dismissed', '')
    expect((await api.findings('2025-06-01'))[0]?.decision?.action).toBe('dismissed')

    expect((await api.undo('a', '2025-06-01')).decision?.action).toBe('confirmed')
    expect((await api.undo('a', '2025-06-01')).decision).toBeNull()
  })
})
