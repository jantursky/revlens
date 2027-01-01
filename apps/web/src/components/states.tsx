import { CircleAlert, Inbox, LoaderCircle } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import type { Load } from '@/lib/useLoad'

export function Empty({ children }: { children: ReactNode }) {
  return (
    <p className="flex items-center gap-2 py-6 text-muted-foreground">
      <Inbox aria-hidden className="size-5 shrink-0" strokeWidth={1.5} />
      {children}
    </p>
  )
}

/** Loading, error and then the content. */
export function Loaded<T>({ load, children }: { load: Load<T>; children: (data: T) => ReactNode }) {
  if (load.error) {
    return (
      <div role="alert" className="flex flex-wrap items-center gap-3 py-4 text-conflict">
        <CircleAlert aria-hidden className="size-5 shrink-0" strokeWidth={1.5} />
        <span>{load.error.message}</span>
        <Button variant="outline" size="sm" onClick={load.reload}>
          Try again
        </Button>
      </div>
    )
  }
  if (load.data === null) {
    return (
      <p role="status" className="flex items-center gap-2 py-6 text-muted-foreground">
        <LoaderCircle aria-hidden className="size-5 animate-spin motion-reduce:animate-none" strokeWidth={1.5} />
        Loading
      </p>
    )
  }
  return <div aria-busy={load.loading}>{children(load.data)}</div>
}
