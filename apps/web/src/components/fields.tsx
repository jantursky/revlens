import { useId, type ReactNode } from 'react'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import type { Target } from '@/lib/api'
import type { Machine } from '@/lib/types'

export function Field({ label, children }: { label: string; children: (id: string) => ReactNode }) {
  const id = useId()
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <label htmlFor={id} className="text-sm text-muted-foreground">
        {label}
      </label>
      {children(id)}
    </div>
  )
}

export function Select({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: { value: string; label: string }[]
  onChange: (value: string) => void
}) {
  return (
    <Field label={label}>
      {(id) => (
        <NativeSelect id={id} value={value} onChange={(e) => onChange(e.target.value)} className="w-full">
          {options.map((option) => (
            <NativeSelectOption key={option.value} value={option.value}>
              {option.label}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      )}
    </Field>
  )
}

export function ModelSelect({ machines, value, onChange }: { machines: Machine[]; value: string; onChange: (model: string) => void }) {
  const options = machines.map((m) => ({ value: m.model, label: m.model }))
  return <Select label="Machine model" value={value} options={options} onChange={onChange} />
}

export function MachineFields({
  machines,
  target,
  onChange,
}: {
  machines: Machine[]
  target: Target
  onChange: (target: Target) => void
}) {
  return (
    <>
      <ModelSelect machines={machines} value={target.model} onChange={(model) => onChange({ ...target, model })} />
      <Field label="Serial number">
        {(id) => (
          <Input
            id={id}
            type="number"
            min={1}
            value={target.serial || ''}
            onChange={(e) => onChange({ ...target, serial: Math.max(0, Math.trunc(Number(e.target.value))) })}
          />
        )}
      </Field>
    </>
  )
}
