import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { ConversationView, JobView } from '@/components/conversation'
import { Header, type View } from '@/components/header'
import { PasteDialog } from '@/components/paste-dialog'
import { Evidence, type Tab } from '@/components/proof'
import { ProposalsPage } from '@/components/proposals-page'
import { Queue } from '@/components/queue'
import { ResultsPage } from '@/components/results-page'
import { Toast, type Notice } from '@/components/toast'
import { Button } from '@/components/ui/button'
import {
  get,
  judged,
  requestDraft,
  saveFeedback,
  saveFinished,
  stateOf,
  type Asked,
  type Conversation,
  type Turn,
  type Workspace,
} from '@/lib'

const MINUTE_LIMIT = 120 // Groq's minute limit clears within this many seconds; a longer wait is the day limit
const NEW: Asked = { message: '', conversation: null, email: '', workspace: null }
const WRITING = 'This takes a few seconds. You can go on with another message.'

/** A pasted message without a saved draft: it is being written, needs an answer, or failed. */
export type Job = {
  key: string
  asked: Asked
  state: 'writing' | 'waiting' | 'choose' | 'failed' | 'unsaved'
  note: string
  since: number // when the writing started
  progress: string // names this attempt, to ask the server which step it is at
  choices: Workspace[]
  turn?: Turn // when the draft came but could not be saved
}

export function Desk({ onClosed }: { onClosed: () => void }) {
  const [view, setView] = useState<View>('desk')
  const [jobs, setJobs] = useState<Job[]>([])
  const [past, setPast] = useState<Conversation[] | null>([])
  const [selected, setSelected] = useState<string | null>(location.hash.slice(1) || null)
  const [turns, setTurns] = useState<Record<string, Turn[]>>({})
  const [source, setSource] = useState(0)
  const [tab, setTab] = useState<Tab>('account') // shows Proof when no account was read
  const [edits, setEdits] = useState<Record<string, string>>({}) // by conversation, until it is finished
  const [editing, setEditing] = useState(false)
  const [pasting, setPasting] = useState<Asked | null>(null)
  const [notice, setNotice] = useState<(Notice & { key: number }) | null>(null)
  const count = useRef(0)
  const removed = useRef(new Set<string>())
  const customers = useRef<Record<string, Pick<Asked, 'email' | 'workspace'>>>({}) // never stored, so gone after a reload
  const current = useRef(selected)

  useEffect(() => {
    void refresh().then((found) => {
      if (selected) void load(selected)
      else if (found) pick(ordered(found, [])[0] ?? null)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the page opens
  }, [])

  const say = (message: Notice) => setNotice({ ...message, key: ++count.current })

  async function refresh() {
    const found = await get<Conversation[]>('/api/conversations')
    if (found === 'closed') return onClosed()
    setPast(found)
    return found
  }

  async function load(id: string) {
    const found = await get<Turn[]>(`/api/conversations/${encodeURIComponent(id)}`)
    if (found === 'closed') return onClosed()
    if (found) return setTurns((before) => ({ ...before, [id]: found }))
    if (current.current === id) pick(null)
    say({ text: 'This conversation could not be opened.' })
  }

  /** What J and K go through, in the order of the list. */
  function ordered(conversations: Conversation[] | null, open: Job[]) {
    const left = conversations?.filter((c) => !c.finished) ?? []
    const sorted = (['ready', 'check', 'person'] as const).flatMap((state) => left.filter((c) => stateOf(c) === state))
    return [...open.map((job) => job.key), ...sorted.map((c) => c.id)]
  }

  /** The address holds the conversation, so a reload shows it again. */
  function pick(id: string | null) {
    current.current = id
    setSelected(id)
    setSource(0)
    setTab('account')
    setEditing(false)
    scrollTo(0, 0) // on a phone the page itself scrolls
    const saved = id && !id.startsWith('job-')
    history.replaceState(null, '', saved ? `#${id}` : location.pathname)
    if (saved && !turns[id]) void load(id)
  }

  function move(by: number) {
    const all = ordered(past, jobs)
    if (all.length) pick(all[Math.max(0, Math.min(all.length - 1, selected ? all.indexOf(selected) + by : 0))])
  }

  /** The neighbour to show when this one leaves the list. */
  function neighbour(id: string) {
    const all = ordered(past, jobs)
    const at = all.indexOf(id)
    return all[at + 1] ?? all[at - 1] ?? null
  }

  function change(key: string, values: Partial<Job>) {
    setJobs((before) => before.map((job) => (job.key === key ? { ...job, ...values } : job)))
  }

  function start(asked: Asked) {
    const key = `job-${++count.current}`
    setJobs((before) => [{ key, asked, state: 'writing', note: WRITING, since: Date.now(), progress: '', choices: [] }, ...before])
    setView('desk')
    pick(key)
    void run(key, asked)
  }

  async function run(key: string, asked: Asked) {
    let progress: string = crypto.randomUUID()
    change(key, { asked, state: 'writing', note: WRITING, since: Date.now(), progress })
    let answer = await requestDraft(asked, progress)
    if (answer !== 'closed' && 'wait' in answer && answer.wait <= MINUTE_LIMIT) {
      for (let left = answer.wait; left > 0 && !removed.current.has(key); left--) {
        change(key, { state: 'waiting', note: `Groq's limit clears in ${left} s. Then it tries once more.` })
        await new Promise((done) => setTimeout(done, 1000))
      }
      if (removed.current.has(key)) return
      progress = crypto.randomUUID()
      change(key, { state: 'writing', note: WRITING, since: Date.now(), progress })
      answer = await requestDraft(asked, progress)
    }
    if (answer === 'closed') return onClosed()
    if ('choose' in answer) {
      return change(key, {
        state: 'choose',
        choices: answer.choose,
        note: `This email has ${answer.choose.length} workspaces. Nothing in them has been read yet.`,
      })
    }
    if ('problem' in answer) return change(key, { state: 'failed', note: answer.problem })
    if ('wait' in answer) {
      const back = new Date(Date.now() + answer.wait * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      const note =
        answer.wait <= MINUTE_LIMIT
          ? 'Groq is still at its limit. Your message is still here, so try again in a minute.'
          : `Today's drafts are used up. They return at about ${back}. Your message is still here.`
      return change(key, { state: 'failed', note })
    }

    const { turn, conversation } = answer
    if (!turn.id) return change(key, { state: 'unsaved', turn })
    customers.current[conversation] = { email: asked.email, workspace: turn.result.account?.workspace?.id ?? null }
    setEdits((before) => Object.fromEntries(Object.entries(before).filter(([id]) => id !== conversation)))
    await Promise.all([refresh(), load(conversation)])
    setJobs((before) => before.filter((job) => job.key !== key))
    if (current.current === key || current.current === conversation) pick(conversation)
  }

  function remove(key: string) {
    removed.current.add(key)
    const next = neighbour(key)
    setJobs((before) => before.filter((job) => job.key !== key))
    if (selected === key) pick(next)
  }

  const job = jobs.find((j) => j.key === selected)
  const shown = job?.turn ? [job.turn] : selected ? turns[selected] : undefined
  const turn = shown?.at(-1)
  const finished = Boolean(past?.find((c) => c.id === selected)?.finished)
  const edit = selected ? edits[selected] : undefined
  const changed = edit !== undefined && edit !== turn?.result.draft.reply
  const blocked = turn && judged(turn.result).failed && !changed // C never copies a failed draft that nobody changed

  async function reopen(id: string) {
    if (!(await saveFinished(id, false))) return say({ text: 'This was not saved. Try again.' })
    setNotice(null)
    await refresh()
    setView('desk')
    pick(id)
  }

  async function finish(copy = true) {
    if (!turn || !selected) return
    const id = selected
    const draft = turn.result.draft.reply
    const text = edits[id] ?? draft
    const edited = text !== draft
    if (copy) {
      try {
        await navigator.clipboard.writeText(text)
      } catch {
        return say({
          text: 'This browser blocked copying. Select the reply and copy it.',
          action: ['Finish anyway', () => void finish(false)],
        })
      }
    }
    if (!turn.id) return remove(id)
    const next = neighbour(id)
    const kept = edited
      ? await saveFeedback(turn.id, { rating: 'sent something else', reason: turn.feedback?.reason ?? '', sent: text })
      : true
    if (!kept || !(await saveFinished(id, true))) return say({ text: 'The reply is copied, but this was not saved. Try again.' })
    const done = copy ? 'Reply copied. Paste it to the customer.' : 'Finished.'
    say({
      text: edited ? 'Your version is copied, and saved beside the draft.' : done,
      rate: edited
        ? undefined
        : async (rating, reason) => {
            const saved = await saveFeedback(turn.id!, { rating, reason, sent: null })
            if (saved) void load(id)
            return saved
          },
      action: ['Undo', () => void reopen(id)],
    })
    if (edited) void load(id)
    await refresh()
    if (current.current === id) pick(next)
  }

  const onKey = useEffectEvent((e: KeyboardEvent) => {
    const typing = e.target instanceof HTMLElement && /^(INPUT|TEXTAREA)$/.test(e.target.tagName)
    if (e.key === 'Escape' && editing) return setEditing(false)
    if (view !== 'desk' || typing || pasting || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return
    const key = e.key.toLowerCase()
    if (key === 'p') setPasting(NEW)
    else if (key === 'j') move(1)
    else if (key === 'k') move(-1)
    else if (key === 'c' && turn && !finished && !blocked) void finish()
    else if (key === 'e' && turn && !finished) setEditing(!editing)
    else if (/^[1-9]$/.test(key) && turn && turn.result.draft.citations[Number(key) - 1]) {
      setSource(Number(key) - 1)
      setTab('proof')
    } else return
    e.preventDefault()
  })
  useEffect(() => {
    const listen = (e: KeyboardEvent) => onKey(e)
    addEventListener('keydown', listen)
    return () => removeEventListener('keydown', listen)
  }, [])

  const doneToday = past?.filter((c) => c.finished && new Date(c.finished).toDateString() === new Date().toDateString())
  return (
    <div className="grid min-h-screen grid-cols-[minmax(0,1fr)] grid-rows-[auto_minmax(0,1fr)] md:h-screen">
      <Header view={view} setView={setView} onPaste={() => setPasting(NEW)} />
      {view === 'proposals' && <ProposalsPage onClosed={onClosed} />}
      {view === 'results' && <ResultsPage onClosed={onClosed} />}
      <main hidden={view !== 'desk'} className="block min-h-0 [&[hidden]]:hidden! md:grid md:grid-cols-[minmax(0,1fr)_340px] md:grid-rows-[auto_minmax(0,1fr)] lg:grid-cols-[300px_minmax(0,1fr)_400px] lg:grid-rows-1">
        <Queue jobs={jobs} past={past} selected={selected} pick={pick} />
        {job && !job.turn ? (
          <JobView
            job={job}
            onChoose={(workspace) => void run(job.key, { ...job.asked, workspace })}
            onRetry={() => void run(job.key, job.asked)}
            onEdit={() => {
              remove(job.key)
              setPasting(job.asked)
            }}
            onRemove={() => remove(job.key)}
          />
        ) : shown && selected ? (
          <ConversationView
            id={selected}
            turns={shown}
            finished={finished}
            edit={edits[selected] ?? null}
            editing={editing}
            onEdit={(text) => setEdits((before) => ({ ...before, [selected]: text }))}
            onProof={(index) => {
              setSource(index)
              setTab('proof')
            }}
            onToggleEdit={() => setEditing(!editing)}
            onFinish={() => void finish()}
            onReopen={() => void reopen(selected)}
            onFollowUp={() => setPasting({ ...NEW, ...customers.current[selected], conversation: selected })}
          />
        ) : selected ? (
          <p role="status" className="p-10 text-muted-foreground">
            Opening the conversation.
          </p>
        ) : (
          <section className="flex min-h-[60vh] flex-col justify-center gap-3.5 bg-primary p-[clamp(28px,6vw,96px)] text-primary-foreground md:col-span-2">
            <h2 className="text-[clamp(44px,8vw,104px)] leading-none font-semibold tracking-tighter">
              {doneToday?.length ? 'All answered.' : 'Ready when they write.'}
            </h2>
            <p className="max-w-[46ch] text-[19px]">
              {doneToday?.length ? `${doneToday.length} finished today. ` : ''}Paste the next message when it arrives.
            </p>
            <div>
              <Button className="h-11 bg-white text-[15px] text-[#16181d] hover:bg-white/85" onClick={() => setPasting(NEW)}>
                Paste a message
              </Button>
            </div>
          </section>
        )}
        {selected && <Evidence key={selected} result={turn?.result ?? null} index={source} pick={setSource} tab={tab} setTab={setTab} />}
      </main>
      {pasting && (
        <PasteDialog
          start={pasting}
          onClose={() => setPasting(null)}
          onSend={(asked) => {
            setPasting(null)
            start(asked)
          }}
        />
      )}
      {notice && <Toast key={notice.key} notice={notice} onClose={() => setNotice(null)} />}
    </div>
  )
}
