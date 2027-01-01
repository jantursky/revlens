import { Monitor, Moon, Sun } from 'lucide-react'
import { useEffect, useState } from 'react'

const CHOICES = [
  { value: 'system', label: 'System theme', icon: Monitor },
  { value: 'light', label: 'Light theme', icon: Sun },
  { value: 'dark', label: 'Dark theme', icon: Moon },
] as const

export function ThemeSwitch() {
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') ?? 'system')

  useEffect(() => {
    localStorage.setItem('theme', theme)
    const system = matchMedia('(prefers-color-scheme: dark)')
    const apply = () =>
      document.documentElement.classList.toggle('dark', theme === 'dark' || (theme === 'system' && system.matches))
    apply()
    system.addEventListener('change', apply)
    return () => system.removeEventListener('change', apply)
  }, [theme])

  return (
    <div role="group" aria-label="Theme" className="flex rounded-full border p-0.5">
      {CHOICES.map(({ value, label, icon: Icon }) => (
        <button
          key={value}
          type="button"
          aria-label={label}
          title={label}
          aria-pressed={theme === value}
          onClick={() => setTheme(value)}
          className="rounded-full p-1.5 aria-pressed:bg-secondary aria-pressed:text-foreground"
        >
          <Icon aria-hidden className="size-4" strokeWidth={1.5} />
        </button>
      ))}
    </div>
  )
}
