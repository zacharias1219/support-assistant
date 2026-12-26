import { Key } from '@/components/header'
import { useEffect, useRef } from 'react'
import { stateOf, type Conversation, type State } from '@/lib'
import type { Job } from '@/components/desk'

export const NAMES: Record<State, string> = { ready: 'Ready to send', check: 'Check first', person: 'Needs a person' }
export const TONES: Record<State, string> = {
  ready: 'bg-primary text-primary-foreground',
  check: 'bg-check text-[#16181d]',
  person: 'bg-person text-person-foreground',
}
const JOBS = { writing: 'Writing', waiting: "Waiting for Groq's limit", choose: 'Choose a workspace', failed: 'No draft', unsaved: 'Not saved' }

function ago(time: string) {
  const minutes = Math.max(0, Math.round((Date.now() - Date.parse(time)) / 60_000))
  if (minutes < 60) return `${minutes} min`
  return minutes < 48 * 60 ? `${Math.round(minutes / 60)} h` : `${Math.round(minutes / 1440)} days`
}

export function Item({ title, about, when, on, pick }: { title: string; about?: string | null; when?: string; on: boolean; pick: () => void }) {
  const row = useRef<HTMLLIElement>(null)
  useEffect(() => {
    if (on) row.current?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }, [on])
  return (
    <li ref={row} className="w-52 flex-none lg:w-auto">
      <button
        type="button"
        aria-current={on}
        onClick={pick}
        className="block min-h-11 w-full cursor-pointer rounded-[10px] p-3 text-left hover:bg-background aria-[current=true]:bg-background aria-[current=true]:shadow-[0_1px_3px_#0002,0_0_0_1px_var(--border)]"
      >
        <span className="flex justify-between gap-2">
          <b className={`text-[15px] font-semibold ${about ? 'truncate' : 'line-clamp-2 break-words'}`}>{title}</b>
          {when && <span className="text-[13px] whitespace-nowrap text-muted-foreground">{when}</span>}
        </span>
        {about && <span className="block truncate text-sm text-muted-foreground">{about}</span>}
      </button>
    </li>
  )
}

export function Group({ name, tone, children }: { name: string; tone: string; children: React.ReactNode }) {
  return (
    <div className="mb-3.5 flex-none">
      <h2 className="flex items-center gap-2 px-3 pb-1.5 text-sm font-semibold whitespace-nowrap">
        <span className={`size-[11px] rounded-[3px] ${tone}`} />
        {name}
      </h2>
      <ul className="flex lg:block">{children}</ul>
    </div>
  )
}

export function Queue(props: {
  jobs: Job[]
  past: Conversation[] | null
  selected: string | null
  pick: (id: string) => void
}) {
  const { jobs, past, selected, pick } = props
  const open = past?.filter((c) => !c.finished) ?? []
  const finished = past?.filter((c) => c.finished) ?? []
  const today = finished.filter((c) => new Date(c.finished!).toDateString() === new Date().toDateString()).length
  const left = open.length + jobs.length
  const item = (c: Conversation) => (
    <Item
      key={c.id}
      title={c.title}
      about={c.workspace}
      when={ago(c.updated)}
      on={c.id === selected}
      pick={() => pick(c.id)}
    />
  )

  return (
    <nav
      aria-label="Messages"
      className="col-span-full flex flex-col gap-3.5 overflow-y-auto border-b bg-secondary px-4 py-2.5 lg:col-span-1 lg:border-r lg:border-b-0 lg:px-3 lg:py-[18px]"
    >
      <div className="hidden px-3 lg:block">
        <h1 className="text-[22px] leading-tight font-semibold">
          {left} {left === 1 ? 'message' : 'messages'} left
        </h1>
        <div className="mt-3 h-1.5 overflow-hidden rounded-[3px] bg-border">
          <div
            className="h-full bg-primary transition-[width] duration-400"
            style={{ width: `${(today / (today + left || 1)) * 100}%` }}
          />
        </div>
      </div>
      {past === null && <p className="px-3 text-sm text-muted-foreground">Past conversations are unavailable.</p>}
      <div className="flex gap-4 overflow-x-auto p-1 lg:block lg:overflow-visible lg:p-0">
        {jobs.length > 0 && (
          <Group name="In progress" tone="bg-input">
            {jobs.map(({ key, asked, state }) => (
              <Item key={key} title={asked.message} about={JOBS[state]} on={key === selected} pick={() => pick(key)} />
            ))}
          </Group>
        )}
        {(['ready', 'check', 'person'] as const).map((state) => {
          const items = open.filter((c) => stateOf(c) === state)
          return (
            items.length > 0 && (
              <Group key={state} name={NAMES[state]} tone={TONES[state]}>
                {items.map(item)}
              </Group>
            )
          )
        })}
        {finished.length > 0 && (
          <details className="flex-none">
            <summary className="cursor-pointer px-3 py-3 text-sm font-semibold whitespace-nowrap">
              Finished ({finished.length})
            </summary>
            <ul className="flex lg:block">{finished.map(item)}</ul>
          </details>
        )}
      </div>
      <p className="mt-auto hidden px-3 text-[13px] leading-loose text-muted-foreground lg:block">
        <Key>J</Key> <Key>K</Key> move <Key>1</Key>–<Key>9</Key> show proof
        <br />
        <Key>C</Key> copy and finish <Key>E</Key> edit
        <br />
        You send every reply yourself.
      </p>
    </nav>
  )
}
