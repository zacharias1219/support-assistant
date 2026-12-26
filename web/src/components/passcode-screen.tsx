import { useEffect, useRef, useState, type CSSProperties, type FormEvent } from 'react'
import type { Letters } from '@/components/letters'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { LETTERS } from '@/lib'

const SETTLE = 900 // ms until the greeting has risen, before the scene takes over its place
const STILL = [
  'top-[5%] right-[3%] rotate-[8deg] max-md:top-[58%]',
  'top-[3%] right-[28%] -rotate-[6deg] max-md:top-[66%] max-md:right-[52%]',
  'top-[74%] right-[6%] -rotate-[11deg] max-md:top-[84%]',
]

function greet(hour: number) {
  return hour >= 5 && hour < 12 ? 'morning.' : hour >= 12 && hour < 18 ? 'afternoon.' : 'evening.'
}

/** The door to the desk. onOpen comes with the right passcode, onGone when this page has left the view. */
export function PasscodeScreen({ onOpen, onGone }: { onOpen: () => void; onGone: () => void }) {
  const [passcode, setPasscode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [flying, setFlying] = useState(false)
  const [leaving, setLeaving] = useState(false)
  const [part] = useState(() => greet(new Date().getHours()))
  const canvas = useRef<HTMLCanvasElement>(null)
  const greeting = useRef<HTMLHeadingElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const letters = useRef<Letters | null>(null)

  useEffect(() => {
    if (matchMedia('(pointer: fine)').matches) input.current?.focus() // on a phone the keyboard would cover the page
  }, [])

  // The scene is extra. Without WebGL, with reduced motion or when it fails to load, the still page stays.
  useEffect(() => {
    const calm = matchMedia('(prefers-reduced-motion: reduce)')
    let run = 0
    function land() {
      run++
      letters.current?.stop()
      letters.current = null
      setFlying(false)
    }
    async function fly() {
      land()
      if (calm.matches) return
      const mine = run
      try {
        const settled = new Promise((done) => setTimeout(done, SETTLE))
        const [{ flyLetters }] = await Promise.all([import('@/components/letters'), document.fonts.ready, settled])
        if (mine !== run) return
        letters.current = flyLetters(canvas.current!, greeting.current!, land)
        letters.current.typed(input.current!.value.length)
        setFlying(true)
      } catch {
        // the still page is complete
      }
    }
    void fly()
    calm.addEventListener('change', fly)
    return () => {
      calm.removeEventListener('change', fly)
      land()
    }
  }, [])

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const r = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ passcode }),
      })
      if (r.ok) {
        onOpen()
        setLeaving(true)
        await letters.current?.leave()
        return onGone()
      }
      setError(r.status === 401 ? 'Wrong passcode' : 'The app did not answer. Try again.')
    } catch {
      setError('The app did not answer. Try again.')
    }
    setBusy(false)
    letters.current?.wrong()
    input.current?.select()
  }

  return (
    <main
      inert={leaving}
      className={`door fixed inset-0 z-50 overflow-x-hidden overflow-y-auto text-white ${leaving ? 'pointer-events-none [clip-path:inset(0_0_100%_0)] transition-[clip-path] delay-350 duration-650 ease-[cubic-bezier(.7,0,.2,1)]' : '[clip-path:inset(0)]'}`}
    >
      <div aria-hidden="true" className={`pointer-events-none fixed inset-0 overflow-hidden transition-opacity duration-300 ${flying ? 'opacity-0' : ''}`}>
        {STILL.map((place, i) => (
          <div
            key={place}
            className={`absolute w-[clamp(150px,21vw,320px)] bg-white p-[clamp(14px,2vw,30px)] pb-[clamp(30px,6vw,90px)] text-[#16181d] shadow-[0_20px_60px_#0004] ${place}`}
          >
            <p className="text-[clamp(16px,2.1vw,31px)] leading-[1.1] font-semibold tracking-tight">{LETTERS[i].question}</p>
            <p className="mt-[8%] text-[clamp(12px,1.35vw,20px)] leading-[1.45]">
              <span className="bg-highlight box-decoration-clone px-1">{LETTERS[i].proof}</span>
            </p>
          </div>
        ))}
      </div>
      <canvas ref={canvas} aria-hidden="true" className={`pointer-events-none fixed inset-0 size-full ${flying ? '' : 'invisible'}`} />

      <div className="relative flex min-h-full flex-col gap-[clamp(16px,3svh,36px)] p-[clamp(18px,3vw,44px)]">
        <p className="flex w-max items-center gap-2.5 rounded-[10px] bg-(--sky) p-1 pr-3 text-[17px] font-semibold">
          <svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">
            <rect width="30" height="30" rx="8" fill="#fff" />
            <path d="M5 17c4 0 6-2 8-6 1 3 3 4 6 4l6-3-3 5c-2 4-6 6-10 6l-4 2 1-4c-2 0-3-2-4-4z" fill="#2340e0" />
          </svg>
          Larkline support
        </p>
        <h1 ref={greeting} className={`greeting w-max font-semibold md:mt-auto ${flying ? 'opacity-0' : ''}`}>
          <span className="block animate-[rise_.7s_cubic-bezier(.2,.8,.2,1)_backwards]">Good </span>
          <span className="block animate-[rise_.7s_.1s_cubic-bezier(.2,.8,.2,1)_backwards]">{part}</span>
        </h1>
        <form
          onSubmit={submit}
          className={`w-full max-w-[640px] rounded-2xl bg-background p-[clamp(16px,2vw,24px)] text-foreground shadow-[0_24px_80px_#0005] transition-[opacity,translate] duration-300 ${leaving ? 'translate-y-6 opacity-0' : ''}`}
        >
          <div className="flex justify-between gap-3 text-[15px] font-medium">
            <label htmlFor="passcode">Passcode</label>
            <p id="passcode-error" role="alert" className="text-right text-destructive">
              {error}
            </p>
          </div>
          <div className="mt-2 flex flex-col gap-2.5 md:flex-row">
            <Input
              ref={input}
              className="passcode h-16 flex-1 rounded-[10px] px-4 font-mono text-[32px] md:text-[32px]"
              style={{ '--typed': passcode.length } as CSSProperties}
              id="passcode"
              type="password"
              autoComplete="current-password"
              aria-describedby="passcode-error"
              aria-invalid={Boolean(error)}
              value={passcode}
              onChange={(e) => {
                setPasscode(e.target.value)
                setError('')
                letters.current?.typed(e.target.value.length)
              }}
            />
            <Button className="h-16 rounded-[10px] px-7 text-[18px]" aria-disabled={busy}>
              {busy ? 'Opening' : 'Open the desk'}
            </Button>
          </div>
        </form>
      </div>
    </main>
  )
}
