import { ApiError } from './errors'
import type { Client, Target } from './client'
import type { Answer, Decision, DocumentSummary, Finding, Impact, Meta, Pair, Period, Pipeline, Row } from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (response.ok) return (await response.json()) as T
  const body: unknown = await response.json().catch(() => null)
  const detail = (body as { detail?: { code?: string; message?: string } } | null)?.detail
  throw new ApiError(
    detail?.code ?? 'failed',
    detail?.message ?? `The server could not handle the request (${response.status}).`,
  )
}

function query(values: Record<string, string | number> | Target): string {
  return new URLSearchParams(Object.entries(values).map(([k, v]) => [k, String(v)])).toString()
}

const decisionPath = (id: string, date: string) =>
  `/api/findings/${encodeURIComponent(id)}/decision?${query({ date })}`

export const httpApi: Client = {
  meta: () => request<Meta>('/api/meta'),
  ask: (question, target, date) => request<Answer>(`/api/ask?${query({ question, ...target, date })}`),
  timeline: (question, target) => request<Period[]>(`/api/timeline?${query({ question, ...target })}`),
  documents: (model) => request<DocumentSummary[]>(`/api/documents?${query({ model })}`),
  pairs: (model) => request<Pair[]>(`/api/compare/pairs?${query({ model })}`),
  compare: (pair) => request<Row[]>(`/api/compare?${query({ ...pair })}`),
  findings: (date) => request<Finding[]>(`/api/findings?${query({ date })}`),
  decide: (id, date, action, note) =>
    request<{ decision: Decision }>(decisionPath(id, date), {
      method: 'PUT',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action, note }),
    }),
  undo: (id, date) => request<{ decision: Decision | null }>(decisionPath(id, date), { method: 'DELETE' }),
  impact: (document) => request<Impact>(`/api/impact?${query({ document })}`),
  pipeline: () => request<Pipeline>('/api/pipeline'),
  pageImage: (document, page) => `/api/documents/${encodeURIComponent(document)}/pages/${page}.png`,
}
