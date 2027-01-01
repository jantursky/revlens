import { useEffect, useState, useSyncExternalStore } from 'react'
import { Loaded } from '@/components/states'
import { ThemeSwitch } from '@/components/theme'
import { api, type Target } from '@/lib/api'
import { formatRoute, parseRoute, type Page, PAGES } from '@/lib/route'
import type { Meta } from '@/lib/types'
import { useLoad } from '@/lib/useLoad'
import { Ask } from '@/pages/Ask'
import { Compare } from '@/pages/Compare'
import { Findings } from '@/pages/Findings'
import { Pipeline } from '@/pages/Pipeline'
import { Timeline } from '@/pages/Timeline'

const DEFAULT_SERIAL = 1000

const title = (page: Page) => page[0]!.toUpperCase() + page.slice(1)

function subscribe(changed: () => void) {
  addEventListener('hashchange', changed)
  return () => removeEventListener('hashchange', changed)
}

const PACKAGE_LINKS = [
  {
    href: 'https://github.com/jantursky/revlens',
    label: 'Revlens on GitHub',
    path: 'M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.2-3.4-1.2-.4-1.1-1.1-1.4-1.1-1.4-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.3 1.1 2.9.8.1-.6.3-1.1.6-1.3-2.2-.3-4.6-1.1-4.6-5a3.9 3.9 0 0 1 1-2.7c-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.7 1a9.4 9.4 0 0 1 5 0c1.9-1.3 2.7-1 2.7-1 .5 1.4.2 2.4.1 2.7a3.9 3.9 0 0 1 1 2.7c0 3.9-2.3 4.7-4.6 5 .4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2z',
  },
  {
    href: 'https://pypi.org/project/revlens/',
    label: 'Revlens on PyPI',
    path: 'm12 2 9 5v10l-9 5-9-5V7l9-5zm0 2.3L5.6 7.8 12 11.4l6.4-3.6L12 4.3zM5 9.5v6.3l6 3.4v-6.3L5 9.5zm14 0-6 3.4v6.3l6-3.4V9.5z',
  },
]

function PackageLinks() {
  return (
    <div className="ml-auto flex gap-1 md:ml-0">
      {PACKAGE_LINKS.map((link) => (
        <a key={link.href} href={link.href} aria-label={link.label} title={link.label} className="rounded-full p-1.5">
          <svg viewBox="0 0 24 24" aria-hidden className="size-5 fill-current">
            <path d={link.path} />
          </svg>
        </a>
      ))}
    </div>
  )
}

export function App() {
  const hash = useSyncExternalStore(subscribe, () => location.hash)
  const { page } = parseRoute(hash)
  const meta = useLoad('meta', () => api.meta())

  useEffect(() => {
    document.title = `${title(page)} · Revlens`
  }, [page])

  return (
    <div className="mx-auto flex min-h-screen max-w-[1200px] flex-col gap-6 px-4 py-4 sm:px-6">
      <button
        type="button"
        className="sr-only rounded-full bg-primary px-4 py-2 text-primary-foreground focus:not-sr-only"
        onClick={() => document.getElementById('content')?.focus()}
      >
        Skip to content
      </button>
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="size-7" />
          <span className="text-xl font-medium text-foreground">Revlens</span>
          {meta.data?.mode === 'recorded' && (
            <span className="rounded-full border px-3 py-1 text-xs" data-testid="recorded">
              Recorded results
            </span>
          )}
        </div>
        <PackageLinks />
        <ThemeSwitch />
        <nav aria-label="Main" className="order-last flex w-full flex-wrap gap-1 md:order-none md:w-auto">
          {PAGES.map((p) => (
            <a
              key={p}
              href={formatRoute({ ...parseRoute(hash), page: p })}
              aria-current={p === page ? 'page' : undefined}
              className="rounded-full px-4 py-2 text-sm aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground"
            >
              {title(p)}
            </a>
          ))}
        </nav>
      </header>
      <main id="content" tabIndex={-1} className="flex-1 pb-12">
        <Loaded load={meta}>{(data) => <Pages page={page} meta={data} />}</Loaded>
      </main>
      <footer className="text-xs text-muted-foreground">
        Every document, machine and maker shown here is invented. Do not use any value for real work.
      </footer>
    </div>
  )
}

function Pages({ page, meta }: { page: Page; meta: Meta }) {
  const [target, setTarget] = useState<Target>(() => {
    const linked = parseRoute(location.hash)
    const model = meta.machines.find((m) => m.model === linked.model)?.model ?? meta.machines[0]?.model ?? ''
    return { model, serial: linked.serial ?? DEFAULT_SERIAL }
  })
  const [date, setDate] = useState(() => parseRoute(location.hash).date ?? meta.default_date)
  const setModel = (model: string) => setTarget({ ...target, model })

  // A link followed in the same tab changes only the address, so the picks follow it.
  useEffect(
    () =>
      subscribe(() => {
        const linked = parseRoute(location.hash)
        const model = meta.machines.find((m) => m.model === linked.model)?.model
        setTarget((current) => {
          const next = { model: model ?? current.model, serial: linked.serial ?? current.serial }
          return next.model === current.model && next.serial === current.serial ? current : next
        })
        if (linked.date) setDate(linked.date)
      }),
    [meta],
  )

  // The picked machine and date are part of the address, so a link opens the same view.
  useEffect(() => {
    const picked = { page, model: target.model, ...(target.serial && { serial: target.serial }), ...(date && { date }) }
    history.replaceState(null, '', formatRoute(picked))
    dispatchEvent(new HashChangeEvent('hashchange'))
  }, [page, target, date])

  if (page === 'compare') return <Compare meta={meta} model={target.model} onModel={setModel} />
  if (page === 'findings') return <Findings meta={meta} date={date} onDate={setDate} />
  if (page === 'timeline') return <Timeline meta={meta} target={target} onTarget={setTarget} />
  if (page === 'pipeline') return <Pipeline />
  return <Ask meta={meta} target={target} onTarget={setTarget} date={date} onDate={setDate} />
}
