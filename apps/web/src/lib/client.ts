import type {
  Action,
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

export interface Target {
  model: string
  serial: number
}

/** What the pages can ask. Answered by the API, or by files in the hosted demo. */
export interface Client {
  meta(): Promise<Meta>
  ask(question: string, target: Target, date: string): Promise<Answer>
  timeline(question: string, target: Target): Promise<Period[]>
  documents(model: string): Promise<DocumentSummary[]>
  pairs(model: string): Promise<Pair[]>
  compare(pair: Pair): Promise<Row[]>
  findings(date: string): Promise<Finding[]>
  decide(id: string, date: string, action: Action, note: string): Promise<{ decision: Decision }>
  undo(id: string, date: string): Promise<{ decision: Decision | null }>
  impact(document: string): Promise<Impact>
  pipeline(): Promise<Pipeline>
  pageImage(document: string, page: number): string
}
