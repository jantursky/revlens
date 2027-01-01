export type Status = 'answered' | 'conflict' | 'undetermined' | 'not_found'
export type FindingKind = 'conflict' | 'undetermined' | 'outdated'
export type Action = 'confirmed' | 'dismissed'
export type Serials = [number, number | null]

export interface Quantity {
  value: number
  unit: string
}

export interface Statement {
  document: string
  clause: string
  /** null when the document says something that could not be read as one value. */
  quantity: Quantity | null
  page: number
  page_size: [number, number]
  box: [number, number, number, number]
  quote: string
}

export interface Stage {
  name: string
  seconds: number
  tokens: number
  cost: number
  recorded?: boolean
}

export interface Machine {
  model: string
  serials: Serials[]
  questions: string[]
}

export interface Meta {
  mode: 'recorded' | 'live'
  first_date: string
  default_date: string
  machines: Machine[]
}

export interface Answer {
  status: Status
  item: string
  quantity: Quantity | null
  sources: Statement[]
  excluded: (Statement & { reason: string; outdated: boolean })[]
  stages: Stage[]
}

export interface Period {
  start: string
  status: Status
  quantity: Quantity | null
  caused_by: string[]
  sources: Statement[]
}

export interface DocumentSummary {
  id: string
  revision: string
  is_manual: boolean
  issued: string
  effective: string | null
  serial_from: number | null
  serial_to: number | null
  serial_note: string
  supersedes: string[]
  items: string[]
}

export interface Pair {
  old: string
  new: string
}

export interface Row {
  item: string
  changed: boolean
  old: Statement | null
  new: Statement | null
}

export interface Decision {
  action: Action
  note: string
}

export interface Finding {
  id: string
  kind: FindingKind
  model: string
  item: string
  serials: Serials[]
  current: Quantity | null
  statements: Statement[]
  decision: Decision | null
}

export interface Impact {
  document: string
  checked: number
  changes: {
    check: { id: string; kind: string; question: string; model: string; serial: number; date: string }
    before: { status: Status; quantity: Quantity | null }
    after: { status: Status; quantity: Quantity | null }
    evidence: Statement[]
  }[]
}

export interface Pipeline {
  mode: Meta['mode']
  build: Stage[]
  benchmark: {
    suite: string
    system: string
    split: string
    questions: number
    correct_answer: number
    correct_abstention: number
    expected_abstentions: number
    stale: number
    wrong_machine: number
    false_alarm: number
    input_tokens: number
    output_tokens: number
    latency_median_s: number
  }[]
}
