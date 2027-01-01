import { CircleCheck, CircleHelp, CircleMinus, GitCompareArrows, History } from 'lucide-react'
import type { FindingKind, Status } from '@/lib/types'

const LOOK = {
  answered: { icon: CircleCheck, label: 'Answered', color: 'text-answered' },
  conflict: { icon: GitCompareArrows, label: 'Conflict', color: 'text-conflict' },
  undetermined: { icon: CircleHelp, label: 'Undetermined', color: 'text-undetermined' },
  not_found: { icon: CircleMinus, label: 'Not found', color: 'text-muted-foreground' },
  outdated: { icon: History, label: 'Outdated value', color: 'text-outdated' },
} as const

export function StatusTag({ kind }: { kind: Status | FindingKind }) {
  const { icon: Icon, label, color } = LOOK[kind]
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${color}`}>
      <Icon aria-hidden className="size-3.5" strokeWidth={1.5} />
      {label}
    </span>
  )
}
