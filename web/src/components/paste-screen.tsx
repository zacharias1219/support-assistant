import { useEffect, useRef, useState } from 'react'
import { DraftCard } from '@/components/draft-card'
import { Pieces } from '@/components/pieces'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { get, requestDraft, type Conversation, type Turn, type Workspace } from '@/lib'

const MINUTE_LIMIT = 120 // Groq's minute limit clears within this many seconds; a longer wait is the day limit

export function PasteScreen({ onClosed }: { onClosed: () => void }) {
  const [message, setMessage] = useState('')
  const [email, setEmail] = useState('')
  const [workspace, setWorkspace] = useState<string | null>(null) // picked, when the email has several
  const [choices, setChoices] = useState<Workspace[]>([])
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [conversation, setConversation] = useState<string | null>(null)
  const [turns, setTurns] = useState<Turn[]>([])
  const [past, setPast] = useState<Conversation[] | null>([])
  const latest = useRef(0) // an answer that arrives after switching conversation is not shown

  useEffect(() => {
    void refresh()
    const id = location.hash.slice(1)
    if (id) void open(id)
    return () => void latest.current++
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the page opens
  }, [])

  function start(id: string | null) {
    latest.current++
    setMessage('')
    setEmail('')
    setWorkspace(null)
    setChoices([])
    setNotice('')
    setError('')
    setBusy(false)
    setTurns([])
    remember(id)
    return latest.current
  }

  /** The address holds the conversation, so a reload shows it again. */
  function remember(id: string | null) {
    setConversation(id)
    history.replaceState(null, '', id ? `#${id}` : location.pathname)
  }

  async function refresh() {
    const found = await get<Conversation[]>('/api/conversations')
    if (found === 'closed') onClosed()
    else setPast(found)
  }

  async function open(id: string) {
    const run = start(id)
    const found = await get<Turn[]>(`/api/conversations/${encodeURIComponent(id)}`)
    if (run !== latest.current) return
    if (found === 'closed') onClosed()
    else if (found) setTurns(found)
    else {
      start(null)
      setError('This conversation could not be opened.')
    }
  }

  async function send(picked = workspace) {
    if (!message.trim()) return setNotice('Paste a message first.')
    const run = ++latest.current
    const asked = { message, conversation, email, workspace: picked }
    setChoices([])
    setError('')
    setBusy(true)
    setNotice('Drafting a reply.')
    let answer = await requestDraft(asked)
    if (run === latest.current && answer !== 'closed' && 'wait' in answer && answer.wait <= MINUTE_LIMIT) {
      for (let left = answer.wait; left > 0; left--) {
        setNotice(`Waiting for Groq's limit, ${left} s. Then it tries once more.`)
        await new Promise((done) => setTimeout(done, 1000))
        if (run !== latest.current) return
      }
      setNotice('Drafting a reply.')
      answer = await requestDraft(asked)
    }
    if (answer !== 'closed' && 'turn' in answer) void refresh()
    if (run !== latest.current) return
    setBusy(false)
    setNotice('')
    if (answer === 'closed') onClosed()
    else if ('turn' in answer) {
      const { turn } = answer
      setTurns((before) => [...before, turn])
      remember(answer.conversation)
      setMessage('')
    } else if ('choose' in answer) setChoices(answer.choose)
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
          <Button className="h-11 w-full" onClick={() => start(null)}>
            New conversation
          </Button>
          {past === null && <p className="mt-4 text-sm text-muted-foreground">Past conversations are unavailable.</p>}
          <ul className="mt-4 max-h-60 space-y-1 overflow-y-auto lg:max-h-none">
            {past?.map(({ id, title }) => (
              <li key={id}>
                <Button
                  variant="ghost"
                  aria-current={id === conversation}
                  className="h-11 w-full justify-start font-normal aria-[current=true]:bg-background"
                  onClick={() => open(id)}
                >
                  <span className="truncate">{title}</span>
                </Button>
              </li>
            ))}
          </ul>
        </nav>
        <main className="w-full max-w-4xl space-y-4 p-6">
          <h1 className="text-lg font-semibold">{turns.length ? 'Conversation' : 'New conversation'}</h1>
          {turns.map((turn, i) => (
            <section key={turn.id ?? i} className="space-y-4">
              <p className="whitespace-pre-wrap break-words rounded-xl bg-secondary px-5 py-4">{turn.message}</p>
              <DraftCard turn={turn} />
            </section>
          ))}
          <Textarea
            className={turns.length ? 'min-h-24' : 'min-h-36'}
            aria-label="Customer message"
            placeholder={turns.length ? "Paste the customer's next message" : 'Paste the customer message'}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          <Input
            className="h-11"
            type="email"
            aria-label="Customer's email"
            placeholder="Customer's email, to check their account (optional)"
            autoComplete="off"
            value={email}
            onChange={(e) => {
              setEmail(e.target.value)
              setWorkspace(null)
              setChoices([])
            }}
          />
          {choices.length > 0 && (
            <div role="group" aria-label="Workspaces" className="space-y-3 rounded-xl border px-5 py-4">
              <p>This email has {choices.length} workspaces. Which one is this about?</p>
              <div className="flex flex-wrap gap-2">
                {choices.map(({ id, name, plan }) => (
                  <Button
                    key={id}
                    variant="outline"
                    className="h-auto min-h-11 max-w-full whitespace-normal break-words font-normal"
                    onClick={() => {
                      setWorkspace(id)
                      void send(id)
                    }}
                  >
                    {name}, {plan ?? 'no plan'}
                  </Button>
                ))}
              </div>
              <p className="text-sm text-muted-foreground">Nothing in these accounts is read until you choose.</p>
            </div>
          )}
          <Button className="h-11" disabled={busy} onClick={() => send()}>
            {turns.length ? 'Draft a follow-up' : 'Draft a reply'}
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
          <Pieces result={turns.at(-1)?.result ?? null} busy={busy} />
        </aside>
      </div>
    </div>
  )
}
