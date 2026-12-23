import { useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { FeedbackForm } from '@/components/feedback-form'
import { pieceName, type AccountStatus, type Result, type Turn } from '@/lib'

const NEEDS = {
  kb: 'nothing else',
  account: 'check account',
  ops: 'Tara (ops)',
  bug: 'engineering (bug)',
  unknown: 'your judgement',
}

const NOT_CHECKED: Partial<Record<AccountStatus, string>> = {
  unclear: 'the app could not tell whether it is needed.',
  'no email': "add the customer's email and draft again.",
  'unknown email': 'no customer has exactly this email.',
  unavailable: 'data unavailable.',
}

function Source({ result, index }: { result: Result; index: number }) {
  const { id, quote } = result.draft.citations[index]
  const piece = result.pieces.find((p) => p.id === id)
  const text = piece?.text ?? result.facts[id]
  const at = quote ? (text?.indexOf(quote) ?? -1) : -1
  return (
    <div className="rounded-md bg-secondary px-4 py-3 text-sm">
      <b className="break-words">{piece ? pieceName(piece) : text ? `Fact: ${id}` : `Unknown source: ${id}`}</b>
      {text && at >= 0 ? (
        <p className="mt-1 whitespace-pre-wrap break-words">
          {text.slice(0, at)}
          <mark className="bg-highlight text-inherit">{quote}</mark>
          {text.slice(at + quote.length)}
        </p>
      ) : (
        <>
          <p className="mt-1 text-destructive">The draft quotes “{quote}”, which is not in this source.</p>
          {text && <p className="mt-1 whitespace-pre-wrap break-words">{text}</p>}
        </>
      )}
    </div>
  )
}

export function DraftCard({ turn }: { turn: Turn }) {
  const { result } = turn
  const { reply, note, needs, confidence, citations, checks, retry } = result.draft
  const notChecked =
    result.gate?.allow === false
      ? `the gate refused this message, because: ${result.gate.reason}`
      : result.account && NOT_CHECKED[result.account.status]
  const failed = checks.filter((check) => check.problems.length > 0)
  const [open, setOpen] = useState<number | null>(null)
  const [copied, setCopied] = useState('Copy reply')
  const tone = confidence === 'high' ? 'bg-good text-good-foreground' : 'bg-warn text-warn-foreground'

  return (
    <article aria-label="Draft" className="divide-y rounded-xl border">
      {failed.length > 0 && (
        <div role="alert" className="rounded-t-xl bg-destructive px-5 py-3 text-background">
          <b>{retry === 'done' ? 'Checks failed after one retry.' : 'Checks failed, and the retry could not run.'}</b> Do
          not send this as it is.
          <ul className="mt-1 list-disc break-words pl-5 text-sm">
            {failed.flatMap((check) => check.problems).map((problem, i) => (
              <li key={i}>{problem}</li>
            ))}
          </ul>
        </div>
      )}
      {notChecked && (
        <div role="note" className="break-words bg-warn px-5 py-3 text-warn-foreground first:rounded-t-xl">
          <b>Account not checked:</b> {notChecked}
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2 px-5 py-3">
        <Badge className={tone}>needs: {NEEDS[needs ?? 'unknown']}</Badge>
        <Badge className={tone}>confidence: {confidence}</Badge>
        <Button
          className="ml-auto h-11"
          onClick={() =>
            navigator.clipboard.writeText(reply).then(
              () => setCopied('Copied'),
              () => setCopied('Copy blocked'),
            )
          }
        >
          {copied}
        </Button>
      </div>
      <p className="whitespace-pre-wrap break-words px-5 py-4">{reply}</p>
      <div className="space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold">Sources</h2>
        {citations.length === 0 && <p className="text-sm text-muted-foreground">This draft cites nothing.</p>}
        <div className="flex flex-wrap gap-2">
          {citations.map((c, i) => (
            <Button
              key={i}
              variant="outline"
              aria-expanded={open === i}
              className="h-auto min-h-11 max-w-full whitespace-normal break-words text-left font-normal"
              onClick={() => setOpen(open === i ? null : i)}
            >
              “{c.quote}”
            </Button>
          ))}
        </div>
        {open !== null && <Source result={result} index={open} />}
      </div>
      {note && <p className="px-5 py-4 text-sm text-muted-foreground">For Meera: {note}</p>}
      {turn.id ? (
        <FeedbackForm turn={turn.id} given={turn.feedback} />
      ) : (
        <p className="px-5 py-4 text-sm text-destructive">
          This draft could not be saved. Copy what you need before you leave the page.
        </p>
      )}
    </article>
  )
}
