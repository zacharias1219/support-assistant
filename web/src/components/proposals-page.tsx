import { useState } from 'react'
import { Page, useRead } from '@/components/page'
import { Button } from '@/components/ui/button'
import { decide, factName, type Contradiction, type Proposal } from '@/lib'

function Side({ name, children }: { name: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0">
      <h4 className="mb-1 text-sm text-muted-foreground">{name}</h4>
      <p className="text-[15px] leading-relaxed break-words whitespace-pre-wrap">{children}</p>
    </div>
  )
}

function Card({ proposal, onDecide }: { proposal: Proposal; onDecide: (state: Proposal['state']) => void }) {
  const { kind, question, draft, sent, reason, warnings, state } = proposal
  return (
    <li className="rounded-[10px] border p-5">
      <p className="text-sm text-muted-foreground">{kind === 'card' ? 'New card for the knowledge base' : 'Practice case, never used in a reply'}</p>
      <h3 className="mt-0.5 line-clamp-3 text-lg font-semibold break-words">{question}</h3>
      <div className="mt-4 grid gap-5 md:grid-cols-2">
        <Side name="The draft">{draft}</Side>
        <Side name={sent ? 'What was sent' : 'What was wrong'}>{sent ?? reason}</Side>
      </div>
      {sent && reason && <p className="mt-4 text-[15px] break-words">Why: {reason}</p>}
      {warnings.length > 0 && (
        <ul className="mt-4 rounded-[10px] bg-bad px-4.5 py-3.5 text-[15px] break-words" aria-label="Look at this first">
          {warnings.map((warning, i) => (
            <li key={i}>{warning}</li>
          ))}
        </ul>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        {state === 'waiting' ? (
          <>
            <Button className="h-11 text-[15px]" onClick={() => onDecide('accepted')}>
              {kind === 'card' ? 'Accept and use it' : 'Keep as a practice case'}
            </Button>
            <Button variant="outline" className="h-11 text-[15px]" onClick={() => onDecide('rejected')}>
              Reject
            </Button>
          </>
        ) : (
          <>
            <span className="mr-2 text-[15px] font-semibold">{state === 'accepted' ? 'Accepted' : 'Rejected'}</span>
            <Button variant="outline" className="h-11 text-[15px]" onClick={() => onDecide('waiting')}>
              Undo
            </Button>
          </>
        )}
      </div>
    </li>
  )
}

function Contradictions({ onClosed }: { onClosed: () => void }) {
  const [found] = useRead<Contradiction[]>('/api/contradictions', onClosed)
  if (found === undefined) return <p role="status">Looking through the cards.</p>
  if (found === null) return <p role="alert">The cards are unavailable. Try again in a minute.</p>
  const used = found.filter((clash) => clash.used).length
  return (
    <div role="status">
      <p className="mb-4 text-[15px]">
        {used ? `${used} in cards that drafts use. Fix or remove these.` : 'None in the cards that drafts use.'}{' '}
        {found.length - used} in old texts that were left out.
      </p>
      <ul className="space-y-3">
        {found.map((clash, i) => (
          <li key={i} className="rounded-[10px] border p-4.5">
            <p className="text-sm text-muted-foreground">
              {clash.card}, {clash.used ? 'used by drafts' : 'left out'}
            </p>
            <div className="mt-2 grid gap-5 md:grid-cols-2">
              <Side name="This text says">{clash.says}</Side>
              <Side name={`The fact sheet says (${factName(clash.fact)})`}>{clash.value}</Side>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function ProposalsPage({ onClosed }: { onClosed: () => void }) {
  const [found, reload] = useRead<Proposal[]>('/api/proposals', onClosed)
  const [looking, setLooking] = useState(false)
  const [problem, setProblem] = useState('')

  async function onDecide(turn: string, state: Proposal['state']) {
    setProblem((await decide(turn, state)) ? '' : 'This was not saved. Try again.')
    reload()
  }

  return (
    <Page
      title="Proposals"
      about="When you change a reply, or say why a draft was bad, it waits here. Nothing is used until a person accepts it, and the fact sheet never changes from here."
    >
      {problem && (
        <p role="alert" className="mb-4 text-destructive">
          {problem}
        </p>
      )}
      {found === undefined ? null : found === null ? (
        <p role="alert">The proposals are unavailable. Try again in a minute.</p>
      ) : found.length === 0 ? (
        <p className="text-lg">Nothing waits. The next reply you edit will show up here.</p>
      ) : (
        <ul className="space-y-4">
          {found.map((proposal) => (
            <Card key={proposal.turn} proposal={proposal} onDecide={(state) => void onDecide(proposal.turn, state)} />
          ))}
        </ul>
      )}
      <h2 className="mt-12 mb-2 text-2xl font-semibold">Contradictions</h2>
      <p className="mb-4 max-w-[62ch] text-muted-foreground">
        Finds texts that give another price, trial length, number of seats or credit rule than the fact sheet.
      </p>
      {looking ? (
        <Contradictions onClosed={onClosed} />
      ) : (
        <Button variant="outline" className="h-11 text-[15px]" onClick={() => setLooking(true)}>
          Look for contradictions
        </Button>
      )}
    </Page>
  )
}
