import { Fragment, useEffect, useEffectEvent, useRef, useState } from 'react'
import { ACT, ALT, Message, Verdict } from '@/components/conversation'
import { Key } from '@/components/header'
import { useRead } from '@/components/page'
import { Group, Item, TONES } from '@/components/queue'
import { Toast, type Notice } from '@/components/toast'
import { Button } from '@/components/ui/button'
import { changes } from '@/diff'
import { decide, factName, type Contradiction, type Proposal } from '@/lib'

const CLASHES = 'contradictions' // selects the check of the cards instead of a proposal
const TEXT = 'text-xl leading-[1.75] break-words whitespace-pre-wrap'
const BODY = 'max-w-[820px] space-y-7 px-[clamp(18px,3vw,40px)] pt-6 pb-10'
const GROUPS = [
  ['waiting', 'Waiting for you', 'bg-primary'],
  ['accepted', 'Accepted', 'bg-person'],
  ['rejected', 'Rejected', 'bg-input'],
] as const
const SAID = { accepted: 'Accepted.', rejected: 'Rejected. Nothing is used.', waiting: 'It waits for you again.' }

function Changed({ draft, sent }: { draft: string; sent: string }) {
  return (
    <p className={TEXT}>
      {changes(draft, sent).map(({ kind, text }, i) => {
        if (kind === 'same') return text
        const words = text.trimEnd()
        return (
          <Fragment key={i}>
            {kind === 'added' ? (
              <ins className="rounded-[3px] bg-primary/15 box-decoration-clone py-0.5 font-medium decoration-primary decoration-2 underline-offset-4">
                {words}
              </ins>
            ) : (
              <del className="text-muted-foreground decoration-destructive decoration-2">{words}</del>
            )}
            {text.slice(words.length) || ' '}
          </Fragment>
        )
      })}
    </p>
  )
}

/** The edit as marked changes, or each text on its own. */
function Edit({ draft, sent }: { draft: string; sent: string }) {
  const [shown, setShown] = useState<'changes' | 'draft' | 'sent'>('changes')
  return (
    <div>
      <div role="group" aria-label="Show" className="-ml-3 mb-2 flex flex-wrap gap-1">
        {([['changes', 'What changed'], ['draft', 'The draft'], ['sent', 'What was sent']] as const).map(([name, label]) => (
          <Button
            key={name}
            variant="ghost"
            aria-pressed={shown === name}
            className="h-11 px-3 text-[15px] aria-pressed:bg-secondary"
            onClick={() => setShown(name)}
          >
            {label}
          </Button>
        ))}
      </div>
      {shown === 'changes' ? <Changed draft={draft} sent={sent} /> : <p className={TEXT}>{shown === 'draft' ? draft : sent}</p>}
    </div>
  )
}

function ProposalView({ proposal, onDecide }: { proposal: Proposal; onDecide: (state: Proposal['state']) => void }) {
  const { kind, question, draft, sent, reason, warnings, state } = proposal
  const card = kind === 'card'
  const risky = warnings.length > 0
  return (
    <>
      <section aria-label="Proposal" className="min-h-0 overflow-y-auto">
        {state === 'waiting' ? (
          <Verdict
            title={risky ? 'Look at this first' : card ? 'Teach this answer?' : 'Keep it for practice?'}
            about={
              risky
                ? 'Something in it needs your eye. Read the warning before you decide.'
                : card
                  ? 'You changed the draft. Accept it, and the next drafts can use your answer.'
                  : 'It would test the assistant later. No reply ever uses it.'
            }
            tone={risky ? TONES.check : TONES.ready}
          >
            <Button className={risky ? ALT : ACT} onClick={() => onDecide('accepted')}>
              {card ? 'Accept and use it' : 'Keep as a practice case'}
              {!risky && <Key>A</Key>}
            </Button>
            <Button className={risky ? ACT : ALT} onClick={() => onDecide('rejected')}>
              Reject <Key>R</Key>
            </Button>
          </Verdict>
        ) : (
          <Verdict
            title={state === 'accepted' ? 'Accepted' : 'Rejected'}
            about={state === 'rejected' ? 'Nothing of it is used.' : card ? 'Drafts can use this answer.' : 'It is kept as a practice case.'}
            tone="bg-secondary"
          >
            <Button variant="outline" className="h-11 text-[15px]" onClick={() => onDecide('waiting')}>
              Undo <Key>U</Key>
            </Button>
          </Verdict>
        )}
        <div className={BODY}>
          {risky && (
            <ul aria-label="Look at this first" className="space-y-1 rounded-[10px] bg-bad px-4.5 py-3.5 break-words">
              {warnings.map((warning, i) => (
                <li key={i}>{warning.charAt(0).toUpperCase() + warning.slice(1)}</li>
              ))}
            </ul>
          )}
          <Message>{question}</Message>
          {sent ? (
            <Edit draft={draft} sent={sent} />
          ) : (
            <div>
              <h3 className="mb-2.5 text-sm font-semibold">The draft</h3>
              <p className={TEXT}>{draft}</p>
            </div>
          )}
        </div>
      </section>
      <section aria-label="About this proposal" className="min-h-0 space-y-6 overflow-y-auto border-t bg-secondary px-5 py-6 md:border-t-0 md:border-l">
        {reason && (
          <div>
            <h3 className="text-sm text-muted-foreground">{sent ? 'Why it was changed' : 'What was wrong'}</h3>
            <p className="mt-1 text-xl leading-snug font-semibold break-words">{reason}</p>
          </div>
        )}
        <div>
          <h3 className="mb-1 text-sm font-semibold">What your choice does</h3>
          <dl className="text-[15px]">
            {[
              ['Accept', card ? 'It becomes a card in the knowledge base.' : 'It becomes a practice case, never used in a reply.'],
              ['Reject', 'Nothing is used.'],
              ['Undo', 'You can take back either choice later.'],
            ].map(([name, effect]) => (
              <div key={name} className="flex gap-4 border-b py-2.5">
                <dt className="w-16 flex-none font-semibold">{name}</dt>
                <dd>{effect}</dd>
              </div>
            ))}
          </dl>
        </div>
        <p className="text-sm text-muted-foreground">
          The fact sheet never changes from here.{sent && ' The greeting, the sign-off and any promise are cut from what was sent.'}
        </p>
      </section>
    </>
  )
}

function Contradictions({ onClosed }: { onClosed: () => void }) {
  const [found, reload] = useRead<Contradiction[]>('/api/contradictions', onClosed)
  const used = found?.filter((clash) => clash.used).length ?? 0
  const old = (found?.length ?? 0) - used
  return (
    <section aria-label="Contradictions" className="min-h-0 overflow-y-auto md:col-span-2">
      <div role="status">
        {found === undefined ? (
          <Verdict title="Reading the cards" about="Each card is compared with the fact sheet." tone={TONES.person} />
        ) : found === null ? (
          <Verdict title="No answer" about="The cards are unavailable. Try again in a minute." tone={TONES.check}>
            <Button className={ACT} onClick={reload}>
              Try again
            </Button>
          </Verdict>
        ) : (
          <Verdict
            title={used ? `${used} to fix` : 'The cards agree'}
            about={`${used ? 'Drafts use these cards. Fix or remove them.' : 'No card that drafts use goes against the fact sheet.'} ${old} more in old texts that were left out.`}
            tone={used ? TONES.check : TONES.ready}
          />
        )}
      </div>
      <div className="max-w-[1100px] px-[clamp(18px,3vw,40px)] pt-6 pb-10">
        <p className="max-w-[62ch] text-muted-foreground">
          This finds texts that give another price, trial length, number of seats or credit rule than the fact sheet.
        </p>
        <ul className="mt-4">
          {found?.map((clash, i) => (
            <li key={i} className="grid gap-x-10 gap-y-4 border-t py-6 md:grid-cols-2">
              <div className="min-w-0">
                <h3 className="text-sm text-muted-foreground">
                  {clash.card}, {clash.used ? 'used by drafts' : 'left out'}
                </h3>
                <p className="mt-1.5 text-lg leading-relaxed break-words whitespace-pre-wrap">{clash.says}</p>
              </div>
              <div className="min-w-0">
                <h3 className="text-sm text-muted-foreground">The fact sheet says ({factName(clash.fact)})</h3>
                <p className="mt-1.5 text-lg leading-relaxed break-words">
                  <mark className="bg-highlight box-decoration-clone px-1 py-0.5 text-[#16181d]">{clash.value}</mark>
                </p>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}

/** Meera's edits wait here, one at a time, laid out like the desk. */
export function ProposalsPage({ onClosed }: { onClosed: () => void }) {
  const [found, reload] = useRead<Proposal[]>('/api/proposals', onClosed)
  const [picked, setPicked] = useState<string | null>(null)
  const [notice, setNotice] = useState<(Notice & { key: number }) | null>(null)
  const count = useRef(0)
  const saving = useRef(false)

  const groups = GROUPS.map(([state, name, tone]) => ({ name, tone, items: found?.filter((p) => p.state === state) ?? [] }))
  const order = groups.flatMap(({ items }) => items.map(({ turn }) => turn))
  const waiting = groups[0].items
  const checking = picked === CLASHES
  const shown = checking ? undefined : (found?.find(({ turn }) => turn === picked) ?? waiting[0])

  async function onDecide({ turn, kind }: Pick<Proposal, 'turn' | 'kind'>, state: Proposal['state']) {
    if (saving.current) return
    saving.current = true
    const saved = await decide(turn, state)
    saving.current = false
    const back = state !== 'waiting'
    setNotice({
      key: ++count.current,
      text: !saved ? 'This was not saved. Try again.' : state === 'accepted' && kind === 'card' ? 'Accepted. The next drafts can use it.' : SAID[state],
      action: saved && back ? ['Undo', () => void onDecide({ turn, kind }, 'waiting')] : undefined,
    })
    if (!saved) return
    const at = waiting.findIndex((p) => p.turn === turn)
    setPicked(back ? ((waiting[at + 1] ?? waiting[at - 1])?.turn ?? null) : turn)
    reload()
  }

  const onKey = useEffectEvent((e: KeyboardEvent) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || document.querySelector('dialog[open]')) return
    if (e.target instanceof HTMLElement && /^(INPUT|TEXTAREA)$/.test(e.target.tagName)) return
    const key = e.key.toLowerCase()
    const open = shown?.state === 'waiting'
    if ((key === 'j' || key === 'k') && order.length) {
      const at = shown ? order.indexOf(shown.turn) + (key === 'j' ? 1 : -1) : 0
      setPicked(order[Math.max(0, Math.min(order.length - 1, at))])
    } else if (key === 'a' && open && !shown.warnings.length) void onDecide(shown, 'accepted')
    else if (key === 'r' && open) void onDecide(shown, 'rejected')
    else if (key === 'u' && shown && !open) void onDecide(shown, 'waiting')
    else return
    e.preventDefault()
  })
  useEffect(() => {
    const listen = (e: KeyboardEvent) => onKey(e)
    addEventListener('keydown', listen)
    return () => removeEventListener('keydown', listen)
  }, [])

  const look = () => setPicked(CLASHES)
  return (
    <main className="block min-h-0 md:grid md:grid-cols-[minmax(0,1fr)_300px] md:grid-rows-[auto_minmax(0,1fr)] lg:grid-cols-[300px_minmax(0,1fr)_340px] lg:grid-rows-1">
      <nav
        aria-label="Proposals"
        className="col-span-full flex flex-col gap-3.5 overflow-y-auto border-b bg-secondary px-4 py-2.5 lg:col-span-1 lg:border-r lg:border-b-0 lg:px-3 lg:py-[18px]"
      >
        <div className="px-3 max-lg:sr-only">
          <h1 className="text-[22px] leading-tight font-semibold">
            {found ? `${waiting.length || 'No'} ${waiting.length === 1 ? 'proposal waits' : 'proposals wait'}` : 'Proposals'}
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            A reply you changed, or a draft you called bad with a reason. Nothing is used until a person accepts it.
          </p>
        </div>
        <div className="flex gap-4 overflow-x-auto p-1 lg:block lg:overflow-visible lg:p-0">
          {groups.map(
            ({ name, tone, items }) =>
              items.length > 0 && (
                <Group key={name} name={name} tone={tone}>
                  {items.map(({ turn, question, kind, warnings }) => (
                    <Item
                      key={turn}
                      title={question}
                      about={`${kind === 'card' ? 'Card' : 'Practice case'}${warnings.length ? ', look first' : ''}`}
                      on={turn === shown?.turn}
                      pick={() => setPicked(turn)}
                    />
                  ))}
                </Group>
              ),
          )}
          <Group name="Check the cards" tone="bg-highlight">
            <Item title="Look for contradictions" about="Cards against the fact sheet" on={checking} pick={look} />
          </Group>
        </div>
        <p className="mt-auto hidden px-3 text-[13px] leading-loose text-muted-foreground lg:block">
          <Key>J</Key> <Key>K</Key> move <Key>A</Key> accept
          <br />
          <Key>R</Key> reject <Key>U</Key> undo
        </p>
      </nav>
      {checking ? (
        <Contradictions onClosed={onClosed} />
      ) : shown ? (
        <ProposalView key={shown.turn} proposal={shown} onDecide={(state) => void onDecide(shown, state)} />
      ) : found === undefined ? (
        <p role="status" className="p-10 text-muted-foreground">
          Opening the proposals.
        </p>
      ) : found === null ? (
        <p role="alert" className="p-10">
          The proposals are unavailable. Try again in a minute.
        </p>
      ) : (
        <section className="flex min-h-[60vh] flex-col justify-center gap-3.5 bg-primary p-[clamp(28px,6vw,96px)] text-primary-foreground md:col-span-2">
          <h2 className="text-[clamp(44px,8vw,104px)] leading-none font-semibold tracking-tighter">Nothing waits.</h2>
          <p className="max-w-[46ch] text-[19px]">The next reply you edit will show up here.</p>
          <div>
            <Button className={ACT} onClick={look}>
              Look for contradictions
            </Button>
          </div>
        </section>
      )}
      {notice && <Toast key={notice.key} notice={notice} onClose={() => setNotice(null)} />}
    </main>
  )
}
