import { useState } from 'react'
import { Citation } from '@/components/evidence'
import { Hero } from '@/components/hero'
import { Field, MachineFields, Select } from '@/components/fields'
import { Empty, Loaded } from '@/components/states'
import { StatusTag } from '@/components/status'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Slider } from '@/components/ui/slider'
import { api, type Target } from '@/lib/api'
import { dayFromNumber, dayNumber, formatAnswer, formatSeconds } from '@/lib/format'
import type { Answer, Meta, Period } from '@/lib/types'
import { useLoad } from '@/lib/useLoad'

export interface AskProps {
  meta: Meta
  target: Target
  onTarget: (target: Target) => void
  date: string
  onDate: (date: string) => void
}

export function Ask({ meta, target, onTarget, date, onDate }: AskProps) {
  const samples = meta.machines.find((m) => m.model === target.model)?.questions ?? []
  const [typed, setTyped] = useState('')
  const [asked, setAsked] = useState('')
  const question = asked && samples.includes(asked) ? asked : asked || (samples[0] ?? '')
  const ready = question !== '' && target.serial > 0 && date !== ''
  const key = ready ? JSON.stringify([question, target, date]) : null
  const answer = useLoad(key, () => api.ask(question, target, date))
  const history = useLoad(ready ? JSON.stringify([question, target]) : null, () => api.timeline(question, target))

  return (
    <div className="space-y-6">
      <h1 className="text-3xl">Ask</h1>
      <Hero />
      <Card className="gap-4 p-6">
        <div className="grid gap-4 sm:grid-cols-3">
          <MachineFields
            machines={meta.machines}
            target={target}
            onChange={(next) => {
              if (next.model !== target.model) setAsked('')
              onTarget(next)
            }}
          />
          <Field label="Date of the work">
            {(id) => <Input id={id} type="date" value={date} onChange={(e) => onDate(e.target.value)} />}
          </Field>
        </div>
        <Select
          label="Sample question"
          value={samples.includes(question) ? question : ''}
          options={[
            ...(samples.includes(question) ? [] : [{ value: '', label: 'Your own question' }]),
            ...samples.map((q) => ({ value: q, label: q })),
          ]}
          onChange={setAsked}
        />
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault()
            if (typed.trim()) setAsked(typed.trim())
          }}
        >
          <div className="min-w-0 flex-1 basis-64">
            <Field label="Or type a question">
              {(id) => <Input id={id} value={typed} maxLength={500} onChange={(e) => setTyped(e.target.value)} />}
            </Field>
          </div>
          <Button type="submit">Ask</Button>
        </form>
        {meta.mode === 'recorded' && (
          <p className="text-sm text-muted-foreground">
            This demo replays recorded model results, so only the sample questions can be matched.
          </p>
        )}
      </Card>

      <section aria-label="Answer" aria-live="polite">
        {ready ? (
          <Loaded load={answer}>{(data) => <Result question={question} answer={data} />}</Loaded>
        ) : (
          <Empty>Enter a serial number and a date to get an answer.</Empty>
        )}
      </section>

      {ready && (
        <section aria-labelledby="over-time" className="space-y-3">
          <h2 id="over-time" className="text-2xl">
            Over time
          </h2>
          <DateSlider meta={meta} date={date} onDate={onDate} />
          <Loaded load={history}>{(periods) => <Periods periods={periods} date={date} onDate={onDate} />}</Loaded>
        </section>
      )}
    </div>
  )
}

function Result({ question, answer }: { question: string; answer: Answer }) {
  return (
    <Card className="gap-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <StatusTag kind={answer.status} />
        <p className="text-sm text-muted-foreground">{question}</p>
      </div>
      <p data-testid="answer" className="text-4xl font-medium tracking-tight text-foreground tabular-nums">
        {formatAnswer(answer.status, answer.quantity)}
      </p>
      {answer.status === 'conflict' && <p>Both sources below are in force and no rule says which wins.</p>}
      {answer.status === 'undetermined' && <p>A document may apply, but it cannot be decided from what it states.</p>}
      {answer.sources.length > 0 && (
        <div>
          <h2 className="text-base">Sources</h2>
          <ul>
            {answer.sources.map((s) => (
              <Citation key={`${s.document}-${s.clause}-${s.quote}`} statement={s} />
            ))}
          </ul>
        </div>
      )}
      {answer.excluded.length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm text-foreground">
            Why other values were not used ({answer.excluded.length})
          </summary>
          <ul>
            {answer.excluded.map((s) => (
              <Citation key={`${s.document}-${s.clause}-${s.quote}`} statement={s} note={s.reason} />
            ))}
          </ul>
        </details>
      )}
      <p className="text-xs text-muted-foreground">
        {answer.stages
          .map((s) => `${s.name} ${formatSeconds(s.seconds)}${s.recorded ? ' (recorded)' : ''}`)
          .join(', ')}
        . No language model was called.
      </p>
    </Card>
  )
}

function DateSlider({ meta, date, onDate }: { meta: Meta; date: string; onDate: (date: string) => void }) {
  const [first, last] = [dayNumber(meta.first_date), dayNumber(meta.default_date)]
  return (
    <div className="space-y-2">
      <Slider
        min={first}
        max={last}
        step={1}
        value={[Math.min(last, Math.max(first, dayNumber(date)))]}
        onValueChange={([day]) => day !== undefined && onDate(dayFromNumber(day))}
        thumbLabel="Date slider"
        thumbText={date}
      />
      <div className="flex justify-between text-xs text-muted-foreground">
        <span>{meta.first_date}</span>
        <span className="text-foreground">{date}</span>
        <span>{meta.default_date}</span>
      </div>
    </div>
  )
}

function Periods({ periods, date, onDate }: { periods: Period[]; date: string; onDate: (date: string) => void }) {
  if (periods.length === 0) return <Empty>No document has ever stated this for the machine.</Empty>
  const current = periods.findLastIndex((p) => p.start <= date)
  return (
    <ol className="space-y-2">
      {periods.map((period, index) => (
        <li key={period.start}>
          <button
            type="button"
            aria-current={index === current ? 'true' : undefined}
            onClick={() => onDate(period.start)}
            className="flex w-full flex-wrap items-baseline justify-between gap-2 rounded-2xl border bg-card px-4 py-3 text-left aria-current:border-foreground"
          >
            <span className="text-sm">From {period.start}</span>
            <span className="font-medium text-foreground tabular-nums">
              {formatAnswer(period.status, period.quantity)}
            </span>
            <span className="text-sm text-muted-foreground">
              {period.caused_by.length ? `changed by ${period.caused_by.join(', ')}` : ''}
            </span>
          </button>
        </li>
      ))}
    </ol>
  )
}
