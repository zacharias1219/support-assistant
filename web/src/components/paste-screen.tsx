import { useRef, useState } from 'react'
import { Pieces, type Found } from '@/components/pieces'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

const NO_ANSWER = 'The app did not answer. Your message is still here, so try again.'

export function PasteScreen({ onClosed }: { onClosed: () => void }) {
  const [message, setMessage] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [found, setFound] = useState<Found | null>(null)
  const latest = useRef(0) // an answer that arrives after "New conversation" is dropped

  function reset() {
    latest.current++
    setNotice('')
    setError('')
    setBusy(false)
    setFound(null)
  }

  async function send() {
    reset()
    if (!message.trim()) return setNotice('Paste a message first.')
    const run = latest.current
    setBusy(true)
    let result: Found | null = null
    let problem = ''
    try {
      const r = await fetch('/api/pieces', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      })
      if (r.status === 401) return onClosed()
      if (r.ok) result = await r.json()
      else if (r.status === 503) problem = (await r.json()).detail
      else if (r.status === 422) problem = 'This message is too long. Paste at most 10,000 characters.'
      else problem = NO_ANSWER
    } catch {
      problem = NO_ANSWER
    }
    if (run !== latest.current) return
    setBusy(false)
    setFound(result)
    setError(problem)
    if (result) setNotice('Writing the draft is not built yet. The pieces found are listed under “Why this answer”.')
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b px-5 py-4">
        <b className="flex-1">Larkline Support / Assistant</b>
        <small className="text-muted-foreground">Drafts only, you send every reply</small>
      </header>
      <div className="grid flex-1 grid-cols-1 lg:grid-cols-[240px_minmax(0,1fr)_330px]">
        <nav aria-label="Conversations" className="bg-secondary p-4">
          <Button
            className="h-11 w-full"
            onClick={() => {
              reset()
              setMessage('')
            }}
          >
            New conversation
          </Button>
        </nav>
        <main className="w-full max-w-4xl space-y-4 p-6">
          <h1 className="text-lg font-semibold">New conversation</h1>
          <Textarea
            className="min-h-36"
            aria-label="Customer message"
            placeholder="Paste the customer message"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          <Button className="h-11" disabled={busy} onClick={send}>
            Draft a reply
          </Button>
          <p role="status" className="text-muted-foreground">
            {notice}
          </p>
          {error && (
            <p role="alert" className="rounded-md border border-destructive px-4 py-3 text-destructive">
              {error}
            </p>
          )}
        </main>
        <aside className="min-w-0 bg-secondary p-5">
          <h2 className="mb-2 font-semibold">Why this answer</h2>
          <Pieces found={found} busy={busy} />
        </aside>
      </div>
    </div>
  )
}
