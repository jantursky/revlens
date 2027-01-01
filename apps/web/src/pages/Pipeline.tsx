import { Loaded } from '@/components/states'
import { Card } from '@/components/ui/card'
import { api } from '@/lib/api'
import { formatSeconds } from '@/lib/format'
import type { Pipeline as Data, Stage } from '@/lib/types'
import { useLoad } from '@/lib/useLoad'

const SYSTEMS: Record<string, string> = {
  A: 'Plain vector RAG',
  B: 'Vector RAG with date and serial filter',
  C: 'Revlens',
}

export function Pipeline() {
  const pipeline = useLoad('pipeline', () => api.pipeline())
  return (
    <div className="space-y-6">
      <h1 className="text-3xl">Pipeline</h1>
      <Loaded load={pipeline}>{(data) => <Content data={data} />}</Loaded>
    </div>
  )
}

function Content({ data }: { data: Data }) {
  return (
    <>
      <Card className="gap-3 overflow-x-auto p-6">
        <h2 className="text-2xl">Reading the documents</h2>
        <p className="text-sm">Measured once, when the demo data was made. Timings of one answer are shown under it on Ask.</p>
        <Stages stages={data.build} />
      </Card>
      <Card className="gap-3 overflow-x-auto p-6">
        <h2 className="text-2xl">Benchmark</h2>
        <p className="text-sm">
          Synthetic documents written by the author of the system. Money cost is zero for all three: everything ran
          on one local machine.
        </p>
        <table className="w-full text-sm tabular-nums">
          <caption className="sr-only">Benchmark results by suite, machines and system</caption>
          <thead>
            <tr className="text-left text-muted-foreground">
              {['Suite', 'Machines', 'System', 'Correct', 'Abstained', 'Stale', 'Wrong machine', 'False alarms', 'Tokens', 'Median time'].map((h) => (
                <th key={h} scope="col" className="p-2 font-normal">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.benchmark.map((r) => (
              <tr key={`${r.suite}-${r.split}-${r.system}`} className="border-t">
                <td className="p-2">{r.suite}</td>
                <td className="p-2">{r.split === 'dev' ? 'development' : 'held out'}</td>
                <th scope="row" className="p-2 text-left font-normal text-foreground">{SYSTEMS[r.system] ?? r.system}</th>
                <td className="p-2">{r.correct_answer} of {r.questions - r.expected_abstentions}</td>
                <td className="p-2">{r.correct_abstention} of {r.expected_abstentions}</td>
                <td className="p-2">{r.stale}</td>
                <td className="p-2">{r.wrong_machine}</td>
                <td className="p-2">{r.false_alarm}</td>
                <td className="p-2">{r.input_tokens + r.output_tokens}</td>
                <td className="p-2">{formatSeconds(r.latency_median_s)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  )
}

function Stages({ stages }: { stages: Stage[] }) {
  return (
    <table className="w-full max-w-xl text-sm tabular-nums">
      <caption className="sr-only">Time, tokens and cost per stage</caption>
      <thead>
        <tr className="text-left text-muted-foreground">
          {['Stage', 'Time', 'Tokens', 'Cost'].map((h) => (
            <th key={h} scope="col" className="p-2 font-normal">
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {stages.map((s) => (
          <tr key={s.name} className="border-t">
            <th scope="row" className="p-2 text-left font-normal text-foreground">{s.name}</th>
            <td className="p-2">{formatSeconds(s.seconds)}</td>
            <td className="p-2">{s.tokens}</td>
            <td className="p-2">{s.cost}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
