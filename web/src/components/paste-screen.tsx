import { useEffect, useRef, useState } from 'react'
import { DraftCard } from '@/components/draft-card'
import { Pieces } from '@/components/pieces'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { requestDraft, type Result } from '@/lib'

const MINUTE_LIMIT = 120 // Groq's minute limit clears within this many seconds; a longer wait is the day limit

export function PasteScreen({ onClosed }: { onClosed: () => void }) {
  const [message, setMessage] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Result | null>(null)
  const latest = useRef(0) // an answer that arrives after "New conversation" is dropped

  useEffect(() => () => void latest.current++, [])

  function reset() {
    latest.current++
    setNotice('')
    setError('')
    setBusy(false)
    setResult(null)
  }

  async function send() {
    reset()
    if (!message.trim()) return setNotice('Paste a message first.')
    const run = latest.current
    setBusy(true)
    setNotice('Drafting a reply.')
    let answer = await requestDraft(message)
    if (run !== latest.current) return
    if (answer !== 'closed' && 'wait' in answer && answer.wait <= MINUTE_LIMIT) {
      for (let left = answer.wait; left > 0; left--) {
        setNotice(`Waiting for Groq's limit, ${left} s. Then it tries once more.`)
        await new Promise((done) => setTimeout(done, 1000))
        if (run !== latest.current) return
      }
      setNotice('Drafting a reply.')
      answer = await requestDraft(message)
      if (run !== latest.current) return
    }
    setBusy(false)
    setNotice('')
    if (answer === 'closed') onClosed()
    else if ('result' in answer) setResult(answer.result)
    else if ('problem' in answer) setError(answer.problem)
    else if (answer.wait <= MINUTE_LIMIT) setError('Groq is still at its limit. Your message is still here, so try again in a minute.')
    else {
      const back = new Date(Date.now() + answer.wait * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      setError(`Today's drafts are used up. They return at about ${back}. Your message is still here.`)
    }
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
          {result && <DraftCard result={result} />}
          {error && (
            <p role="alert" className="rounded-md border border-destructive px-4 py-3 text-destructive">
              {error}
            </p>
          )}
        </main>
        <aside className="min-w-0 bg-secondary p-5">
          <h2 className="mb-2 font-semibold">Why this answer</h2>
          <Pieces result={result} busy={busy} />
        </aside>
      </div>
    </div>
  )
}
