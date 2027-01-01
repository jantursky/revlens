import { FileText } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { api } from '@/lib/api'
import { formatQuantity, highlight } from '@/lib/format'
import type { Statement } from '@/lib/types'

export function PageImage({ statement }: { statement: Statement }) {
  return (
    <figure className="relative overflow-hidden rounded-lg border bg-white">
      <img
        src={api.pageImage(statement.document, statement.page)}
        alt={`Page ${statement.page} of ${statement.document}. Highlighted: ${statement.quote}`}
        width={statement.page_size[0]}
        height={statement.page_size[1]}
        className="block h-auto w-full"
      />
      <div
        aria-hidden
        data-testid="highlight"
        className="absolute rounded-sm bg-[#ffd43b]/35 ring-2 ring-[#8a6d00]"
        style={highlight(statement.box, statement.page_size)}
      />
    </figure>
  )
}

export function Citation({ statement, note }: { statement: Statement; note?: string }) {
  const [open, setOpen] = useState(false)
  return (
    <li className="space-y-2 border-t py-3 first:border-t-0">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-medium text-foreground">
          {statement.document}, clause {statement.clause}, page {statement.page}
        </p>
        <p className="text-sm text-foreground tabular-nums">{formatQuantity(statement.quantity)}</p>
      </div>
      <blockquote className="text-sm">“{statement.quote}”</blockquote>
      {note && <p className="text-sm text-muted-foreground">Not used: {note}</p>}
      <Button variant="outline" size="sm" aria-expanded={open} onClick={() => setOpen(!open)}>
        <FileText aria-hidden strokeWidth={1.5} />
        {open ? 'Hide page' : 'Show on page'}
      </Button>
      {open && (
        <div className="max-w-xl">
          <PageImage statement={statement} />
        </div>
      )}
    </li>
  )
}
