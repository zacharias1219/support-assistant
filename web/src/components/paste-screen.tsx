import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

export function PasteScreen() {
  const [message, setMessage] = useState('')
  const [notice, setNotice] = useState('')

  function startNew() {
    setMessage('')
    setNotice('')
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b px-5 py-4">
        <b className="flex-1">Larkline Support / Assistant</b>
        <small className="text-muted-foreground">Drafts only, you send every reply</small>
      </header>
      <div className="grid flex-1 grid-cols-1 lg:grid-cols-[240px_minmax(0,1fr)_330px]">
        <nav aria-label="Conversations" className="bg-secondary p-4">
          <Button className="h-11 w-full" onClick={startNew}>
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
          <Button
            className="h-11"
            onClick={() =>
              setNotice(message.trim() ? 'Drafting is not built yet. Nothing was sent.' : 'Paste a message first.')
            }
          >
            Draft a reply
          </Button>
          <p role="status" className="text-muted-foreground">
            {notice}
          </p>
        </main>
        <aside className="bg-secondary p-5">
          <h2 className="mb-2 font-semibold">Why this answer</h2>
          <p className="text-muted-foreground">The steps, the pieces found and the cost appear here.</p>
        </aside>
      </div>
    </div>
  )
}
