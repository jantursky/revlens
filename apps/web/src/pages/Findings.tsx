import { useState } from 'react'
import { Citation } from '@/components/evidence'
import { Field, Select } from '@/components/fields'
import { Empty, Loaded } from '@/components/states'
import { StatusTag } from '@/components/status'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { api } from '@/lib/api'
import { formatQuantity, formatSerials } from '@/lib/format'
import type { Action, Finding, Meta } from '@/lib/types'
import { useLoad } from '@/lib/useLoad'

const ALL = 'all'
const OPEN = 'open'

export function Findings({ meta, date, onDate }: { meta: Meta; date: string; onDate: (date: string) => void }) {
  const [kind, setKind] = useState(ALL)
  const [model, setModel] = useState(ALL)
  const [state, setState] = useState(ALL)
  const findings = useLoad(date || null, () => api.findings(date))
  const matches = (f: Finding) =>
    (kind === ALL || f.kind === kind) &&
    (model === ALL || f.model === model) &&
    (state === ALL || (f.decision?.action ?? OPEN) === state)
  const options = (values: string[][]) => values.map(([value, label]) => ({ value: value!, label: label! }))

  return (
    <div className="space-y-6">
      <h1 className="text-3xl">Findings</h1>
      <div className="grid gap-4 sm:grid-cols-4">
        <Field label="As of">
          {(id) => <Input id={id} type="date" value={date} onChange={(e) => onDate(e.target.value)} />}
        </Field>
        <Select
          label="Kind"
          value={kind}
          onChange={setKind}
          options={options([[ALL, 'All kinds'], ['conflict', 'Conflicts'], ['undetermined', 'Undetermined'], ['outdated', 'Outdated values']])}
        />
        <Select
          label="Model"
          value={model}
          onChange={setModel}
          options={options([[ALL, 'All models'], ...meta.machines.map((m) => [m.model, m.model])])}
        />
        <Select
          label="Decision"
          value={state}
          onChange={setState}
          options={options([[ALL, 'Any'], [OPEN, 'Not decided'], ['confirmed', 'Confirmed'], ['dismissed', 'Dismissed']])}
        />
      </div>
      <p className="text-sm text-muted-foreground">
        A decision records that you reviewed a finding. It does not change any answer.
      </p>
      <Loaded load={findings}>
        {(all) => {
          const shown = all.filter(matches)
          return (
            <div className="space-y-3">
              <p role="status" className="text-sm">
                {shown.length} of {all.length} findings
              </p>
              {shown.length === 0 && <Empty>Nothing matches these filters.</Empty>}
              {shown.map((f) => (
                <Item key={f.id} finding={f} date={date} onChanged={findings.reload} />
              ))}
            </div>
          )
        }}
      </Loaded>
    </div>
  )
}

function Item({ finding, date, onChanged }: { finding: Finding; date: string; onChanged: () => void }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const run = (change: () => Promise<unknown>) => {
    setBusy(true)
    setError('')
    change()
      .then(onChanged, (e: Error) => setError(e.message))
      .finally(() => setBusy(false))
  }
  const decide = (action: Action) => run(() => api.decide(finding.id, date, action, ''))
  const decided = finding.decision?.action

  return (
    <Card className="gap-3 p-6" data-testid="finding">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <StatusTag kind={finding.kind} />
          <h2 className="text-base">
            {finding.model}: {finding.item}
          </h2>
        </div>
        <p className="text-sm text-muted-foreground">Serial numbers: {formatSerials(finding.serials)}</p>
      </div>
      {finding.current && <p className="text-sm">In force now: {formatQuantity(finding.current)}</p>}
      <details>
        <summary className="cursor-pointer text-sm text-foreground">Evidence ({finding.statements.length})</summary>
        <ul>
          {finding.statements.map((s) => (
            <Citation key={`${s.document}-${s.clause}-${s.quote}`} statement={s} />
          ))}
        </ul>
      </details>
      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" disabled={busy || decided === 'confirmed'} onClick={() => decide('confirmed')}>
          Confirm
        </Button>
        <Button size="sm" variant="outline" disabled={busy || decided === 'dismissed'} onClick={() => decide('dismissed')}>
          Dismiss
        </Button>
        <Button size="sm" variant="ghost" disabled={busy || !decided} onClick={() => run(() => api.undo(finding.id, date))}>
          Undo
        </Button>
        <span role="status" className="text-sm text-muted-foreground">
          {decided ? `You ${decided} this.` : 'Not decided.'}
        </span>
      </div>
      {error && (
        <p role="alert" className="text-sm text-conflict">
          {error}
        </p>
      )}
    </Card>
  )
}
