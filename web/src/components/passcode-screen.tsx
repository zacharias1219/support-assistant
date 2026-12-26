import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

export function PasscodeScreen({ onOpen }: { onOpen: () => void }) {
  const [passcode, setPasscode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const r = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ passcode }),
      })
      if (r.ok) return onOpen()
      setError(r.status === 401 ? 'Wrong passcode' : 'The app did not answer. Try again.')
    } catch {
      setError('The app did not answer. Try again.')
    }
    setBusy(false)
  }

  return (
    <form onSubmit={submit} className="mx-auto mt-[16vh] grid max-w-sm gap-3 p-5">
      <h1 className="text-3xl font-bold">Larkline Support</h1>
      <label htmlFor="passcode">Passcode</label>
      <Input
        className="h-11"
        id="passcode"
        type="password"
        autoComplete="current-password"
        value={passcode}
        onChange={(e) => setPasscode(e.target.value)}
      />
      <Button className="h-11" disabled={busy}>Open</Button>
      <p role="alert" className="min-h-6 text-destructive">
        {error}
      </p>
    </form>
  )
}
