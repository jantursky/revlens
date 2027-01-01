import type { Quantity, Serials, Status } from './types'

const DAY_MS = 86_400_000
const MS_PER_SECOND = 1000

const NO_VALUE: Record<Exclude<Status, 'answered'>, string> = {
  conflict: 'Sources conflict',
  undetermined: 'Cannot determine',
  not_found: 'Not in the documents',
}

export function formatQuantity(quantity: Quantity | null): string {
  return quantity ? `${quantity.value} ${quantity.unit}` : 'Value not read'
}

export function formatAnswer(status: Status, quantity: Quantity | null): string {
  if (status !== 'answered') return NO_VALUE[status]
  return quantity ? formatQuantity(quantity) : NO_VALUE.not_found
}

export function formatSerials(ranges: Serials[]): string {
  return ranges
    .map(([from, to]) => {
      if (to === null) return from === 1 ? 'all serial numbers' : `${from} and higher`
      return `${from} to ${to}`
    })
    .join(', ')
}

export function formatSeconds(seconds: number): string {
  return seconds < 1 ? `${(seconds * MS_PER_SECOND).toFixed(1)} ms` : `${seconds.toFixed(2)} s`
}

export function dayNumber(isoDate: string): number {
  return Date.parse(`${isoDate}T00:00:00Z`) / DAY_MS
}

export function dayFromNumber(day: number): string {
  return new Date(day * DAY_MS).toISOString().slice(0, 10)
}

export function highlight(box: [number, number, number, number], page: [number, number]) {
  const [x0, top, x1, bottom] = box
  const [width, height] = page
  const share = (part: number, whole: number) => `${Number(((part / whole) * 100).toFixed(3))}%`
  return {
    left: share(x0, width),
    top: share(top, height),
    width: share(x1 - x0, width),
    height: share(bottom - top, height),
  }
}
