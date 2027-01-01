import type { Client, Target } from './client'
import { ApiError } from './errors'
import type {
  Answer,
  Decision,
  DocumentSummary,
  Finding,
  Impact,
  Meta,
  Pair,
  Period,
  Pipeline,
  Row,
} from './types'

const DECISIONS = 'revlens-decisions'

type Read = (path: string) => Promise<unknown>
type Storage = Pick<globalThis.Storage, 'getItem' | 'setItem'>
type StoredMeta = Meta & { finding_days: string[] }

/** The last entry of an ascending list that is not after `value`, or the first one. */
export function latest<T extends number | string>(entries: T[], value: T): T {
  return entries.findLast((entry) => entry <= value) ?? entries[0]!
}

export function createStaticApi(read: Read, storage: Storage): Client {
  const cache = new Map<string, Promise<unknown>>()
  const load = <T>(path: string): Promise<T> => {
    if (!cache.has(path)) {
      cache.set(path, read(path).catch((error: unknown) => {
        cache.delete(path)
        throw error
      }))
    }
    return cache.get(path) as Promise<T>
  }

  const history = (): Record<string, Decision[]> =>
    JSON.parse(storage.getItem(DECISIONS) ?? '{}') as Record<string, Decision[]>
  const store = (id: string, change: (own: Decision[]) => Decision[]) => {
    const all = history()
    const own = change(all[id] ?? [])
    storage.setItem(DECISIONS, JSON.stringify({ ...all, [id]: own }))
    return own.at(-1) ?? null
  }

  const segment = async ({ model, serial }: Target) => {
    const meta = await load<StoredMeta>('meta.json')
    const serials = meta.machines.find((m) => m.model === model)?.serials ?? []
    return latest(serials.map(([from]) => from), serial)
  }
  const missing = () =>
    new ApiError('no_recording', 'This question has no recorded result. Pick a sample question.')

  return {
    meta: () => load<Meta>('meta.json'),
    async ask(question, target, date) {
      const stored = await load<{ days: string[]; answers: Record<string, Answer> }>(`answers/${target.model}.json`)
      const answer = stored.answers[`${question}|${await segment(target)}|${latest(stored.days, date)}`]
      if (!answer) throw missing()
      return answer
    },
    async timeline(question, target) {
      const stored = await load<Record<string, Period[]>>(`timelines/${target.model}.json`)
      const periods = stored[`${question}|${await segment(target)}`]
      if (!periods) throw missing()
      return periods
    },
    documents: (model) => load<DocumentSummary[]>(`documents-${model}.json`),
    pairs: (model) => load<Pair[]>(`pairs-${model}.json`),
    compare: (pair) => load<Row[]>(`compare/${pair.old}__${pair.new}.json`),
    async findings(date) {
      const meta = await load<StoredMeta>('meta.json')
      const found = await load<Finding[]>(`findings/${latest(meta.finding_days, date)}.json`)
      const decided = history()
      return found.map((f) => ({ ...f, decision: decided[f.id]?.at(-1) ?? null }))
    },
    async decide(id, _date, action, note) {
      const decision = { action, note }
      store(id, (own) => [...own, decision])
      return { decision }
    },
    async undo(id) {
      return { decision: store(id, (own) => own.slice(0, -1)) }
    },
    impact: (document) => load<Impact>(`impact/${document}.json`),
    pipeline: () => load<Pipeline>('pipeline.json'),
    pageImage: (document, page) => `/data/pages/${encodeURIComponent(document)}-${page}.png`,
  }
}

export async function readFile(path: string): Promise<unknown> {
  const response = await fetch(`/data/${path.split('/').map(encodeURIComponent).join('/')}`)
  if (!response.ok) throw new ApiError('not_found', `The demo has no file ${path}.`)
  return response.json()
}
