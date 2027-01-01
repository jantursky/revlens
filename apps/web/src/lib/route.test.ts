import { describe, expect, it } from 'vitest'
import { formatRoute, parseRoute } from './route'

describe('route', () => {
  it('reads the page and the picked machine and date from the hash', () => {
    expect(parseRoute('#/compare?model=VH-200&serial=5&date=2026-01-02')).toEqual({
      page: 'compare',
      model: 'VH-200',
      serial: 5,
      date: '2026-01-02',
    })
  })

  it('falls back to the first page and drops values it cannot use', () => {
    expect(parseRoute('#/nope?serial=-4&date=soon')).toEqual({ page: 'ask' })
    expect(parseRoute('')).toEqual({ page: 'ask' })
  })

  it('writes what it can read back', () => {
    const route = { page: 'timeline', model: 'OA-7', serial: 12, date: '2025-05-05' } as const
    expect(parseRoute(formatRoute(route))).toEqual(route)
  })
})
