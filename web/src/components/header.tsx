import { useState } from 'react'
import { Button } from '@/components/ui/button'

export function Key({ children }: { children: string }) {
  return (
    <kbd className="hidden rounded border border-current px-1.5 py-0.5 font-mono text-[13px] leading-none opacity-80 md:inline">
      {children}
    </kbd>
  )
}

const saved = localStorage.getItem('theme')
if (saved) document.documentElement.dataset.theme = saved

export type View = 'desk' | 'proposals' | 'results'
const VIEWS: [View, string][] = [
  ['desk', 'Messages'],
  ['proposals', 'Proposals'],
  ['results', 'Results'],
]

export function Header({ view, setView, onPaste }: { view: View; setView: (view: View) => void; onPaste: () => void }) {
  const [dark, setDark] = useState(() => (saved ? saved === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches))

  function flip() {
    const theme = dark ? 'light' : 'dark'
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
    setDark(!dark)
  }

  return (
    <header className="flex flex-wrap items-center gap-2 border-b px-5 py-2.5">
      <svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true" className="flex-none">
        <rect width="30" height="30" rx="8" className="fill-primary" />
        <path d="M5 17c4 0 6-2 8-6 1 3 3 4 6 4l6-3-3 5c-2 4-6 6-10 6l-4 2 1-4c-2 0-3-2-4-4z" fill="#fff" />
      </svg>
      <b className="flex-1 truncate text-[17px] font-semibold">Larkline support</b>
      <nav aria-label="Pages" className="order-last flex w-full gap-1 md:order-none md:w-auto">
        {VIEWS.map(([name, label]) => (
          <Button
            key={name}
            variant={view === name ? 'secondary' : 'ghost'}
            aria-current={view === name ? 'page' : undefined}
            className="h-11 flex-1 text-[15px] md:flex-none"
            onClick={() => setView(name)}
          >
            {label}
          </Button>
        ))}
      </nav>
      <Button variant="ghost" className="size-11" aria-label="Dark mode" aria-pressed={dark} onClick={flip}>
        <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true" className="size-5">
          <circle cx="10" cy="10" r="7" />
          <path d="M10 3v14a7 7 0 0 0 0-14z" fill="currentColor" />
        </svg>
      </Button>
      <Button className="h-11 text-[15px]" onClick={onPaste}>
        <span>
          Paste<span className="hidden md:inline"> a message</span>
        </span>
        <Key>P</Key>
      </Button>
    </header>
  )
}
