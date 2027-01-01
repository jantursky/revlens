export const PAGES = ['ask', 'compare', 'findings', 'timeline', 'pipeline'] as const
export type Page = (typeof PAGES)[number]

export interface Route {
  page: Page
  model?: string
  serial?: number
  date?: string
}

export function parseRoute(hash: string): Route {
  const [path = '', search = ''] = hash.split('?')
  const values = new URLSearchParams(search)
  const route: Route = { page: PAGES.find((p) => path === `#/${p}`) ?? 'ask' }
  const model = values.get('model')
  const serial = Number(values.get('serial'))
  const date = values.get('date')
  if (model) route.model = model
  if (Number.isInteger(serial) && serial > 0) route.serial = serial
  if (date && /^\d{4}-\d{2}-\d{2}$/.test(date)) route.date = date
  return route
}

export function formatRoute({ page, ...values }: Route): string {
  const search = new URLSearchParams(Object.entries(values).map(([k, v]) => [k, String(v)])).toString()
  return `#/${page}${search && `?${search}`}`
}
