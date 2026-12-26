import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { FeedbackForm } from '@/components/feedback-form'
import { Key } from '@/components/header'
import { NAMES, TONES } from '@/components/queue'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { judged, stateOf, stepOf, type AccountStatus, type Result, type Turn } from '@/lib'
import type { Job } from '@/components/desk'

const NOT_CHECKED: Partial<Record<AccountStatus, string>> = {
  unclear: 'the app could not tell whether it is needed.',
  'no email': "paste the message again with the customer's email.",
  'unknown email': 'no customer has exactly this email.',
  unavailable: 'data unavailable.',
}

export const ACT = 'h-11 bg-white text-[15px] text-[#16181d] hover:bg-white/85'
export const ALT = 'h-11 border border-current bg-transparent text-[15px] text-inherit hover:bg-black/10'

function reason({ draft, account }: Result, changed: boolean) {
  if (judged({ draft } as Result).failed && changed) return 'The original draft failed a check. Your version has not been checked.'
  if (judged({ draft } as Result).failed) return 'A check failed. Read why below, and do not send this as it is.'
  if (draft.needs === 'ops') return 'Tara in ops has to act on this. The reply promises nothing.'
  if (draft.needs === 'bug') return 'An engineer has to look at this. The reply promises nothing.'
  if (draft.needs === 'account') {
    if (!account?.investigation) return 'The cause is somewhere in their account.'
    return draft.confidence === 'not sure'
      ? 'Their account was checked, but the cause is not certain. Read the Account tab first.'
      : 'The cause was found in their account. Compare it with the record on the Account tab.'
  }
  if (draft.confidence === 'not sure') return 'The assistant is not sure of this answer.'
  return 'The help pages answer this, and every check passed.'
}

export function Verdict({ title, about, tone, children }: { title: string; about: string; tone: string; children?: React.ReactNode }) {
  return (
    <div className={`px-[clamp(18px,3vw,40px)] py-6 transition-colors duration-300 starting:bg-person ${tone}`}>
      <h2 className="text-[34px] leading-[1.1] font-semibold tracking-tight">{title}</h2>
      <p className="mt-1.5 max-w-[58ch] break-words">{about}</p>
      {children && <div className="mt-4.5 flex flex-wrap gap-2">{children}</div>}
    </div>
  )
}

export function Message({ children }: { children: string }) {
  return (
    <p className="rounded-[4px_14px_14px_14px] bg-secondary px-4.5 py-3.5 break-words whitespace-pre-wrap">{children}</p>
  )
}

function List({ name, items }: { name: string; items: string[] }) {
  return (
    <div className="mt-2.5">
      <h4 className="text-sm text-muted-foreground">{name}</h4>
      <ul className="mt-0.5 list-disc pl-5">
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    </div>
  )
}

function CopyButton({ text, name }: { text: string; name: string }) {
  const [label, setLabel] = useState(name)
  const copy = () =>
    navigator.clipboard.writeText(text).then(
      () => setLabel('Copied'),
      () => setLabel('This browser blocked copying. Select the text.'),
    )
  return (
    <Button variant="outline" className="h-11 text-[15px]" onClick={copy}>
      {label}
    </Button>
  )
}

function Elapsed({ since, progress }: { since: number; progress: string }) {
  const [now, setNow] = useState(since)
  const [step, setStep] = useState('Reading the message')
  useEffect(() => {
    const tick = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(tick)
  }, [])
  useEffect(() => {
    let gone = false
    const ask = setInterval(() => void stepOf(progress).then((at) => at && !gone && setStep(at)), 700)
    return () => {
      gone = true
      clearInterval(ask)
    }
  }, [progress])
  return (
    <p className="mt-3 flex items-center gap-2 font-mono text-[15px]">
      <span className="size-2.5 animate-pulse rounded-full bg-current" />
      {step} <span aria-hidden>{Math.max(0, Math.round((now - since) / 1000))} s</span>
    </p>
  )
}

/** Everything the next person needs, as one plain message. */
function handoverText({ who, why, found, missing, report }: NonNullable<Result['handover']>, message: string) {
  const list = (name: string, items: string[]) => (items.length > 0 ? `${name}:\n${items.map((item) => `- ${item}`).join('\n')}` : '')
  return [`For ${who}`, why, `The customer wrote:\n${message}`, list('Found in the account', found), list('Still missing', missing), report]
    .filter(Boolean)
    .join('\n\n')
}

const GOES = {
  kb: 'Answered in the reply',
  ops: 'Goes to Tara in ops',
  bug: 'Goes to Rohan in engineering',
  account: 'Someone has to look into the account',
}

/** Each question of a message that holds several, where it goes, and the sources of its answer. */
function Questions({ result, onProof }: { result: Result; onProof: (index: number) => void }) {
  const { problems = [], draft } = result
  if (problems.length < 2) return null
  return (
    <section aria-label="Questions in this message">
      <h3 className="mb-2.5 text-sm font-semibold">{problems.length} questions in this message</h3>
      <ol className="divide-y rounded-[10px] border">
        {problems.map(({ question, needs }, i) => (
          <li key={i} className="px-4.5 py-3 text-[15px] break-words">
            <p className="font-semibold">{question}</p>
            <div className="flex flex-wrap items-center gap-x-3 text-muted-foreground">
              {GOES[needs]}
              {draft.citations.map(
                (citation, at) =>
                  citation.question === i + 1 && (
                    <button
                      key={at}
                      type="button"
                      className="min-h-6 cursor-pointer font-semibold text-foreground underline underline-offset-4"
                      onClick={() => onProof(at)}
                    >
                      Source {at + 1}
                    </button>
                  ),
              )}
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}

/** A message that has no draft yet, and what Meera can do about it. */
export function JobView({ job, onChoose, onRetry, onEdit, onRemove }: {
  job: Job
  onChoose: (workspace: string) => void
  onRetry: () => void
  onEdit: () => void
  onRemove: () => void
}) {
  const { state, note, choices, asked } = job
  const titles = { writing: 'Writing the draft', waiting: 'Waiting for Groq', choose: 'Choose a workspace', failed: 'No draft', unsaved: '' }
  return (
    <section aria-label="Conversation" className="min-h-0 overflow-y-auto">
      <div role={state === 'failed' ? 'alert' : 'status'}>
        <Verdict title={titles[state]} about={note} tone={state === 'choose' || state === 'failed' ? TONES.check : TONES.person}>
          {state === 'writing' && <Elapsed key={job.progress} since={job.since} progress={job.progress} />}
          {state === 'failed' && (
            <>
              <Button className={ACT} onClick={onRetry}>
                Try again
              </Button>
              <Button className={ALT} onClick={onEdit}>
                Change the message
              </Button>
            </>
          )}
          {(state === 'failed' || state === 'choose') && (
            <Button className={ALT} onClick={onRemove}>
              Remove this message
            </Button>
          )}
        </Verdict>
      </div>
      <div className="max-w-[820px] space-y-6 px-[clamp(18px,3vw,40px)] py-6">
        <Message>{asked.message}</Message>
        {state === 'choose' && (
          <div role="group" aria-label="Workspaces">
            <h3 className="mb-2.5 text-lg font-semibold">Which workspace are they writing about?</h3>
            <div className="grid gap-2">
              {choices.map(({ id, name, plan }) => (
                <Button
                  key={id}
                  variant="outline"
                  className="h-auto min-h-14 justify-between text-[15px] whitespace-normal"
                  onClick={() => onChoose(id)}
                >
                  <span className="text-left break-words">{name}</span>
                  <span className="font-normal text-muted-foreground">{plan ?? 'no plan'}</span>
                </Button>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  )
}

/** The reply, where a sentence with a source opens it and one without can be taken out. */
function Sentences({ result, onProof, onRemove }: {
  result: Result
  onProof: (index: number) => void
  onRemove: (text: string) => void
}) {
  const { reply, claims, citations } = result.draft
  const parts: React.ReactNode[] = []
  let done = 0
  claims?.forEach((claim, i) => {
    const at = reply.indexOf(claim.text, done)
    if (at < 0) return
    parts.push(reply.slice(done, at))
    done = at + claim.text.length
    if (claim.problem) {
      const without = (reply.slice(0, at).trimEnd() + reply.slice(done)).trim()
      parts.push(
        <span key={i}>
          <mark className="bg-bad box-decoration-clone px-0.5 text-inherit">{claim.text}</mark>{' '}
          <button
            type="button"
            className="min-h-6 cursor-pointer text-[15px] font-semibold text-destructive underline underline-offset-4"
            aria-label={`Remove: ${claim.text}`}
            onClick={() => onRemove(without)}
          >
            Remove
          </button>
        </span>,
      )
    } else if (claim.source) {
      parts.push(
        <span
          key={i}
          role="button"
          tabIndex={0}
          title="Show where this comes from"
          className="cursor-pointer decoration-border decoration-2 underline-offset-[6px] outline-offset-2 hover:underline focus-visible:underline"
          onClick={() => onProof(citations.length + i)}
          onKeyDown={(e) => {
            if (e.key !== 'Enter' && e.key !== ' ') return
            e.preventDefault()
            onProof(citations.length + i)
          }}
        >
          {claim.text}
        </span>,
      )
    } else parts.push(claim.text)
  })
  return [...parts, reply.slice(done)]
}

export function ConversationView(props: {
  id: string
  turns: Turn[]
  finished: boolean
  edit: string | null // the reply as Meera changes it, or null while she reads the draft
  editing: boolean
  onEdit: (text: string) => void
  onProof: (index: number) => void
  onToggleEdit: () => void
  onFinish: () => void
  onReopen: () => void
  onFollowUp: () => void
}) {
  const { id, turns, finished, edit, editing } = props
  const top = useRef<HTMLElement>(null)
  useLayoutEffect(() => {
    top.current?.scrollTo(0, 0) // each conversation starts at its verdict
  }, [id])
  const turn = turns.at(-1)!
  const { result } = turn
  const { reply, note, checks, retry } = result.draft
  const state = stateOf(judged(result))
  const failed = checks.flatMap((check) => check.problems)
  const changed = edit !== null && edit !== reply
  const blocked = failed.length > 0 && !changed
  const notChecked =
    result.gate?.allow === false
      ? `the gate refused this message, because: ${result.gate.reason}`
      : result.account && NOT_CHECKED[result.account.status]

  return (
    <section ref={top} aria-label="Conversation" className="min-h-0 overflow-y-auto">
      {finished ? (
        <Verdict title="Finished" about="A new message from them brings it back too." tone="bg-secondary">
          <Button variant="outline" className="h-11 text-[15px]" onClick={props.onReopen}>
            Bring it back
          </Button>
        </Verdict>
      ) : (
        <Verdict title={NAMES[state]} about={reason(result, changed)} tone={TONES[state]}>
          <Button
            className={blocked ? ALT : state === 'person' ? 'h-11 bg-background text-[15px] text-foreground hover:bg-background/85' : ACT}
            onClick={props.onFinish}
          >
            {blocked ? 'Copy anyway and finish' : 'Copy reply and finish'}
            {!blocked && <Key>C</Key>}
          </Button>
          <Button className={ALT} aria-pressed={editing} onClick={props.onToggleEdit}>
            {editing ? 'Done editing' : 'Edit'}
          </Button>
        </Verdict>
      )}
      <div className="max-w-[820px] space-y-6 px-[clamp(18px,3vw,40px)] pt-6 pb-10">
        {turn.id === null && (
          <p role="alert" className="rounded-[10px] bg-bad px-4.5 py-3.5 text-destructive">
            This draft could not be saved. Copy what you need before you leave the page.
          </p>
        )}
        {turns.slice(0, -1).map((before, i) => (
          <div key={before.id ?? i} className="space-y-3">
            <Message>{before.message}</Message>
            <p className="border-l-2 pl-4 text-[15px] break-words whitespace-pre-wrap text-muted-foreground">
              {before.feedback?.sent ?? before.result.draft.reply}
            </p>
          </div>
        ))}
        <Message>{turn.message}</Message>
        {notChecked && (
          <p role="note" className="rounded-[10px] bg-bad px-4.5 py-3.5 break-words">
            <b className="font-semibold">Account not checked:</b> {notChecked}
          </p>
        )}
        <Questions result={result} onProof={props.onProof} />
        <div>
          <h3 className="mb-2.5 text-sm font-semibold">{edit === null ? 'Draft reply' : 'Your reply'}</h3>
          {editing ? (
            <>
              <label htmlFor="edit" className="text-sm text-muted-foreground">
                What you send is saved beside the draft, so the misses can be studied. The proof covers the original only.
              </label>
              <Textarea
                id="edit"
                autoFocus
                onFocus={(e) => e.target.setSelectionRange(e.target.value.length, e.target.value.length)}
                maxLength={10_000}
                className="mt-2 text-lg leading-relaxed md:text-lg"
                value={edit ?? reply}
                onChange={(e) => props.onEdit(e.target.value)}
              />
            </>
          ) : (
            <p className="text-xl leading-[1.75] break-words whitespace-pre-wrap">
              {edit === null ? <Sentences result={result} onProof={props.onProof} onRemove={props.onEdit} /> : edit}
            </p>
          )}
          {failed.length > 0 && (
            <div role="alert" className="mt-4 rounded-[10px] bg-bad px-4.5 py-3.5">
              <b className="font-semibold">
                {retry === 'done' ? 'Checks failed after one retry.' : 'Checks failed, and the retry could not run.'}
                {changed && ' They covered the original draft, not your version.'}
              </b>
              <ul className="mt-1 list-disc pl-5 text-[15px] break-words">
                {failed.map((problem, i) => (
                  <li key={i}>{problem}</li>
                ))}
              </ul>
            </div>
          )}
          {result.handover && (
            <section aria-label="Handover" className="mt-4.5 rounded-[10px] border px-4.5 py-3.5 text-[15px] break-words">
              <h3 className="font-semibold">For {result.handover.who}</h3>
              <p className="mt-1">{result.handover.why}</p>
              {result.handover.found.length > 0 && <List name="Found in the account" items={result.handover.found} />}
              <List name="Still missing" items={result.handover.missing} />
              {result.handover.report && (
                <details className="mt-2.5">
                  <summary className="cursor-pointer py-2 font-semibold">Bug report</summary>
                  <pre className="mb-3 overflow-x-auto rounded-md bg-secondary p-3 font-sans text-[15px] leading-relaxed break-words whitespace-pre-wrap">
                    {result.handover.report}
                  </pre>
                  <CopyButton name="Copy the report" text={result.handover.report} />
                </details>
              )}
              <div className="mt-3.5">
                <CopyButton name="Copy the handover" text={handoverText(result.handover, turn.message)} />
              </div>
            </section>
          )}
          {note && !result.handover && (
            <p className="mt-4.5 text-[15px] break-words text-muted-foreground">
              <b className="font-semibold text-foreground">For you, Meera:</b> {note}
            </p>
          )}
        </div>
        {finished && turn.id && <FeedbackForm key={turn.id} turn={turn.id} given={turn.feedback} />}
        {turn.id && (
          <Button variant="outline" className="h-11 text-[15px]" onClick={props.onFollowUp}>
            They wrote again
          </Button>
        )}
      </div>
    </section>
  )
}
