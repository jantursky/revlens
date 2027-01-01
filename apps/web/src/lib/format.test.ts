import { describe, expect, it } from 'vitest'
import { dayNumber, dayFromNumber, formatAnswer, formatQuantity, formatSerials, formatSeconds, highlight } from './format'

describe('formatting', () => {
  it('shows a value only for an answered question', () => {
    expect(formatAnswer('answered', { value: 52, unit: 'Nm' })).toBe('52 Nm')
    expect(formatAnswer('conflict', null)).toBe('Sources conflict')
    expect(formatAnswer('undetermined', null)).toBe('Cannot determine')
    expect(formatAnswer('not_found', null)).toBe('Not in the documents')
  })

  it('words serial ranges', () => {
    expect(formatSerials([[1, null]])).toBe('all serial numbers')
    expect(formatSerials([[1, 99], [200, null]])).toBe('1 to 99, 200 and higher')
  })

  it('keeps small durations readable', () => {
    expect(formatSeconds(0.0004)).toBe('0.4 ms')
    expect(formatSeconds(2.5)).toBe('2.50 s')
  })

  it('turns a date into a slider position and back without time zone drift', () => {
    expect(dayNumber('2026-03-02') - dayNumber('2026-03-01')).toBe(1)
    expect(dayFromNumber(dayNumber('2024-03-31'))).toBe('2024-03-31')
  })

  it('places a highlight as a share of the page', () => {
    expect(highlight([50, 100, 150, 200], [500, 1000])).toEqual({
      left: '10%',
      top: '10%',
      width: '20%',
      height: '10%',
    })
  })
})

it('says when a value could not be read', () => {
  expect(formatQuantity(null)).toBe('Value not read')
})
