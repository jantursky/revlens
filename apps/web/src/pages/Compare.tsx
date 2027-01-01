import { useState } from 'react'
import { PageImage } from '@/components/evidence'
import { ModelSelect, Select } from '@/components/fields'
import { Empty, Loaded } from '@/components/states'
import { Card } from '@/components/ui/card'
import { api } from '@/lib/api'
import { formatQuantity } from '@/lib/format'
import type { Meta, Pair, Row, Statement } from '@/lib/types'
import { useLoad } from '@/lib/useLoad'

export function Compare({ meta, model, onModel }: { meta: Meta; model: string; onModel: (model: string) => void }) {
  const pairs = useLoad(model, () => api.pairs(model))
  return (
    <div className="space-y-6">
      <h1 className="text-3xl">Compare</h1>
      <div className="max-w-xs">
        <ModelSelect machines={meta.machines} value={model} onChange={onModel} />
      </div>
      <Loaded load={pairs}>
        {(list) =>
          list.length ? <Comparison key={model} pairs={list} /> : <Empty>This model has only one document.</Empty>
        }
      </Loaded>
    </div>
  )
}

const name = (pair: Pair) => `${pair.old} against ${pair.new}`

function Comparison({ pairs }: { pairs: Pair[] }) {
  const [chosen, setChosen] = useState('')
  const pair = pairs.find((p) => name(p) === chosen) ?? pairs[0]!
  const rows = useLoad(name(pair), () => api.compare(pair))
  return (
    <div className="space-y-4">
      <div className="max-w-md">
        <Select
          label="Documents"
          value={name(pair)}
          options={pairs.map((p) => ({ value: name(p), label: name(p) }))}
          onChange={setChosen}
        />
      </div>
      <Loaded load={rows}>{(data) => <Table key={name(pair)} pair={pair} rows={data} />}</Loaded>
    </div>
  )
}

function Table({ pair, rows }: { pair: Pair; rows: Row[] }) {
  const [selected, setSelected] = useState(() => rows.find((r) => r.changed)?.item ?? rows[0]?.item)
  if (rows.length === 0) return <Empty>These documents state no value for the same item.</Empty>
  const row = rows.find((r) => r.item === selected)
  return (
    <div className="space-y-4">
      <Card className="overflow-x-auto p-2">
        <table className="w-full text-sm">
          <caption className="sr-only">
            Values in {pair.old} and {pair.new}. Choose an item to see both pages.
          </caption>
          <thead>
            <tr className="text-left text-muted-foreground">
              <th scope="col" className="p-3 font-normal">Item</th>
              <th scope="col" className="p-3 font-normal">{pair.old}</th>
              <th scope="col" className="p-3 font-normal">{pair.new}</th>
              <th scope="col" className="p-3 font-normal">Change</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.item} className={`border-t ${r.item === selected ? 'bg-secondary' : ''}`}>
                <th scope="row" className="p-3 text-left font-normal">
                  <button type="button" className="text-left text-foreground underline" aria-pressed={r.item === selected} onClick={() => setSelected(r.item)}>
                    {r.item}
                  </button>
                </th>
                <Value statement={r.old} changed={r.changed} />
                <Value statement={r.new} changed={r.changed} />
                <td className={`p-3 ${r.changed ? 'font-medium text-conflict' : 'text-muted-foreground'}`}>
                  {r.changed ? 'Changed' : 'Same'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
      {row && (
        <div className="grid gap-4 md:grid-cols-2">
          {([['Old', row.old], ['New', row.new]] as const).map(([side, statement]) => (
            <div key={side} className="space-y-2">
              <h2 className="text-base">
                {side}: {statement ? `${statement.document}, page ${statement.page}` : 'not stated'}
              </h2>
              {statement && <PageImage statement={statement} />}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function Value({ statement, changed }: { statement: Statement | null; changed: boolean }) {
  if (!statement) return <td className="p-3 text-muted-foreground">not stated</td>
  const text = formatQuantity(statement.quantity)
  return (
    <td className="p-3 whitespace-nowrap text-foreground tabular-nums">
      {changed ? <mark className="rounded bg-[#ffd43b]/40 px-1 text-foreground">{text}</mark> : text}
    </td>
  )
}
