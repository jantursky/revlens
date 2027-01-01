import { useState } from 'react'
import { Citation } from '@/components/evidence'
import { MachineFields } from '@/components/fields'
import { Empty, Loaded } from '@/components/states'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { api, type Target } from '@/lib/api'
import { formatAnswer } from '@/lib/format'
import type { DocumentSummary, Meta } from '@/lib/types'
import { useLoad } from '@/lib/useLoad'

export function Timeline({ meta, target, onTarget }: { meta: Meta; target: Target; onTarget: (t: Target) => void }) {
  const documents = useLoad(target.model, () => api.documents(target.model))
  return (
    <div className="space-y-6">
      <h1 className="text-3xl">Timeline</h1>
      <div className="grid max-w-md gap-4 sm:grid-cols-2">
        <MachineFields machines={meta.machines} target={target} onChange={onTarget} />
      </div>
      <Loaded load={documents}>
        {(list) => (
          <ol className="space-y-3 border-l pl-4">
            {list.map((d) => (
              <Entry key={d.id} document={d} serial={target.serial} />
            ))}
          </ol>
        )}
      </Loaded>
    </div>
  )
}

function applies(document: DocumentSummary, serial: number): string {
  if (document.serial_note) return `Applicability unclear: ${document.serial_note}`
  const inside = serial >= (document.serial_from ?? 1) && serial <= (document.serial_to ?? Infinity)
  return inside ? `Applies to serial ${serial}` : `Does not apply to serial ${serial}`
}

function Entry({ document, serial }: { document: DocumentSummary; serial: number }) {
  const [open, setOpen] = useState(false)
  return (
    <li>
      <Card className="gap-2 p-6">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base">
            {document.is_manual ? 'Manual' : 'Bulletin'} {document.id}, revision {document.revision}
          </h2>
          <p className="text-sm">
            Issued {document.issued}, {document.effective ? `effective ${document.effective}` : 'effective date not stated'}
          </p>
        </div>
        <p className="text-sm text-foreground">{applies(document, serial)}</p>
        {document.supersedes.length > 0 && <p className="text-sm">Supersedes {document.supersedes.join(', ')}</p>}
        <p className="text-sm text-muted-foreground">{document.items.join(', ')}</p>
        <div>
          <Button variant="outline" size="sm" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? 'Hide impact' : 'What did this document change?'}
          </Button>
        </div>
        {open && <ImpactList document={document.id} />}
      </Card>
    </li>
  )
}

function ImpactList({ document }: { document: string }) {
  const impact = useLoad(document, () => api.impact(document))
  return (
    <Loaded load={impact}>
      {({ changes, checked }) =>
        changes.length === 0 ? (
          <Empty>None of the {checked} saved answers, procedures and tests changes because of it.</Empty>
        ) : (
          <div>
            <p className="text-sm">
              {changes.length} of {checked} saved answers, procedures and tests are invalidated.
            </p>
            <ul>
              {changes.map((c) => (
                <li key={c.check.id} className="border-t py-3">
                  <p className="text-sm font-medium text-foreground">
                    {c.check.kind}: {c.check.question}
                  </p>
                  <p className="text-sm">
                    Serial {c.check.serial} on {c.check.date}: {formatAnswer(c.before.status, c.before.quantity)} before,{' '}
                    {formatAnswer(c.after.status, c.after.quantity)} now.
                  </p>
                  <ul>
                    {c.evidence.map((s) => (
                      <Citation key={`${s.document}-${s.clause}-${s.quote}`} statement={s} />
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          </div>
        )
      }
    </Loaded>
  )
}
