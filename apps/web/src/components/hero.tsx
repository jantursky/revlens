import { Check, Copy } from 'lucide-react'
import { useState } from 'react'

const INSTALL = 'pip install revlens'

function CopyPill({ text, shown, label }: { text: () => string; shown: string; label: string }) {
  const [message, setMessage] = useState('')
  const copy = () =>
    navigator.clipboard.writeText(text()).then(
      () => setMessage('Copied'),
      () => setMessage('Could not copy'),
    )
  return (
    <button
      type="button"
      aria-label={label}
      onClick={copy}
      className="flex items-center gap-2 rounded-full border bg-card px-4 py-2 font-mono text-sm text-foreground"
    >
      <span className="text-left">{shown}</span>
      {message === 'Copied' ? (
        <Check aria-hidden className="size-4 shrink-0" strokeWidth={1.5} />
      ) : (
        <Copy aria-hidden className="size-4 shrink-0" strokeWidth={1.5} />
      )}
      <span role="status" className="sr-only">
        {message}
      </span>
    </button>
  )
}

export function Hero() {
  return (
    <div className="space-y-4">
      <p className="max-w-2xl">
        Revlens is a Python library that answers maintenance questions from machine manuals and service bulletins
        using only the revision valid for a given machine and date. When that cannot be decided, it says so.
      </p>
      <div className="flex flex-wrap gap-2">
        <CopyPill label="Copy the install command" shown={`$ ${INSTALL}`} text={() => INSTALL} />
        <CopyPill
          label="Copy a prompt for an AI assistant"
          shown="Copy prompt for AI"
          text={() =>
            `Read ${location.origin}/llms.txt and add revision-aware answers from maintenance manuals to this Python project with revlens.`
          }
        />
      </div>
    </div>
  )
}
