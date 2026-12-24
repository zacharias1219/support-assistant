import { Button } from '@/components/ui/button'
import { factName, pieceName, proofs, type Finding, type Investigation, type Result } from '@/lib'

/** Which source a citation points to, and where the quote is in it. */
function find(result: Result, index: number) {
  const { id, quote } = proofs(result)[index]
  const piece = result.pieces.find((p) => p.id === id)
  const finding = id.startsWith('finding.') ? result.account?.investigation?.findings[Number(id.slice(8)) - 1] : undefined
  const text = piece?.text ?? finding?.text ?? result.facts[id]
  const kind = piece
    ? piece.kind === 'doc' ? 'Help page' : 'Past conversation'
    : finding ? 'Their account' : text ? 'Fact sheet' : 'Unknown source'
  const name = piece ? pieceName(piece) : finding ? 'Found in the account' : factName(id)
  return { quote, piece, finding, text, kind, name, at: quote && text ? text.indexOf(quote) : -1 }
}

function Source({ result, index }: { result: Result; index: number }) {
  const { quote, piece, finding, text, kind, name, at } = find(result, index)
  return (
    <div>
      <p className="text-sm text-muted-foreground">
        {kind}
        {piece?.date && `, ${piece.date}`}
      </p>
      <h3 className="mt-0.5 mb-3.5 text-xl leading-tight font-semibold break-words">{name}</h3>
      <div className="rounded-[10px] bg-background p-4.5 text-[15px] leading-[1.7] break-words whitespace-pre-wrap shadow-[0_1px_3px_#0002]">
        {text && at >= 0 ? (
          <span className="text-muted-foreground">
            {text.slice(0, at)}
            <mark className="box-decoration-clone bg-highlight px-1 py-[3px] text-[#16181d]">{quote}</mark>
            {text.slice(at + quote.length)}
          </span>
        ) : (
          <>
            <p className="text-destructive">The draft quotes “{quote}”, which is not in this source.</p>
            {text && <p className="mt-2 text-muted-foreground">{text}</p>}
          </>
        )}
      </div>
      {finding && <Rows sources={finding.evidence} evidence={result.account!.investigation!.evidence} />}
    </div>
  )
}

/** The raw rows behind a finding. Each opens as it was read. */
function Rows({ sources, evidence }: { sources: string[]; evidence: Investigation['evidence'] }) {
  return (
    <ul className="mt-2 space-y-1">
      {sources.map((source, i) =>
        source in evidence ? (
          <li key={i}>
            <details>
              <summary className="cursor-pointer py-2 font-mono text-[13px] break-all">{source}</summary>
              <pre className="overflow-x-auto rounded-md bg-secondary p-3 font-mono text-[13px] leading-relaxed break-words whitespace-pre-wrap">
                {JSON.stringify(evidence[source], null, 2)}
              </pre>
            </details>
          </li>
        ) : (
          <li key={i} className="py-2 font-mono text-[13px] break-all text-destructive">
            {source}: never read
          </li>
        ),
      )}
    </ul>
  )
}

/** One lookup in words, such as "logs, service sender, from 2026-11-03". */
function lookupName({ read, table, ...rest }: Record<string, string>) {
  const limits = Object.entries(rest).map(([key, value]) => `${key} ${value}`)
  return [read === 'rows' ? table : read, ...limits].join(', ')
}

function FindingCard({ finding, evidence }: { finding: Finding; evidence: Investigation['evidence'] }) {
  return (
    <li className="rounded-[10px] bg-background px-4 pt-3 pb-2 shadow-[0_1px_3px_#0002]">
      <h4 className="text-[13px] font-semibold text-muted-foreground">
        {finding.about === 'asked' ? 'What they asked about' : 'Also found'}
      </h4>
      <p className="mt-0.5 text-[15px] leading-normal break-words">{finding.text}</p>
      {finding.problems.map((problem, i) => (
        <p key={i} className="mt-1 text-sm break-words text-destructive">
          Not used in the draft: {problem}.
        </p>
      ))}
      <Rows sources={finding.evidence} evidence={evidence} />
    </li>
  )
}

function Account({ result, found }: { result: Result; found: Investigation }) {
  const workspace = result.account!.workspace!
  return (
    <>
      <h3 className="text-xl leading-tight font-semibold break-words">
        {workspace.name}
        {workspace.plan && `, ${workspace.plan}`}
      </h3>
      <p className="mt-1 mb-3.5 text-sm text-muted-foreground">
        {found.now ? `Account data up to ${found.now.slice(0, 16).replace('T', ' ')} UTC` : 'This account has no dated records'}
      </p>
      {found.stopped && (
        <p className="mb-3 text-[15px] break-words text-destructive">
          The check stopped early, at its limit: {found.stopped}. More may be wrong.
        </p>
      )}
      {!found.findings.length && <p className="text-[15px]">No cause was found.</p>}
      <ul className="space-y-2.5">
        {found.findings.map((finding, i) => (
          <FindingCard key={i} finding={finding} evidence={found.evidence} />
        ))}
      </ul>
      {found.unknown && (
        <p className="mt-4 text-[15px] break-words">
          <b className="font-semibold">Not known:</b> {found.unknown}
        </p>
      )}
      <h3 className="mt-6 mb-1.5 text-[15px] font-semibold">What was read</h3>
      <ul>
        {found.steps.map(({ asked, rows, seconds }, i) => (
          <li key={i} className="flex justify-between gap-3 border-b py-2 text-sm">
            <span className="min-w-0 break-words">
              {lookupName(asked)}
              {rows !== null && <span className="text-muted-foreground">, {rows === 1 ? '1 row' : `${rows} rows`}</span>}
            </span>
            <span className="flex-none text-muted-foreground">{seconds.toFixed(2)} s</span>
          </li>
        ))}
        {found.not_checked.map((asked, i) => (
          <li key={`left ${i}`} className="border-b py-2 text-sm break-words text-destructive">
            Not checked: {lookupName(asked)}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-sm text-muted-foreground">
        {found.lookups} of {found.limits.lookups} lookups used, after the overview. Only this workspace was read, and nothing in it can be
        changed from here.
      </p>
    </>
  )
}

function Proof({ result, index, pick }: { result: Result; index: number; pick: (index: number) => void }) {
  const { citations } = result.draft
  const all = proofs(result)
  const at = Math.min(index, all.length - 1)
  if (!all[at]?.id) return <p className="text-muted-foreground">This draft cites nothing.</p>
  return (
    <>
      <Source result={result} index={at} />
      <h3 className="mt-6 mb-1 text-sm font-semibold">Everything this reply rests on</h3>
      <ol>
        {citations.map((citation, i) => (
          <li key={i}>
            <button
              type="button"
              aria-pressed={i === index}
              onClick={() => pick(i)}
              className="group -ml-2 flex w-full cursor-pointer gap-3 rounded-[10px] px-2 py-2.5 text-left hover:bg-background aria-pressed:bg-background"
            >
              <span className="size-6 flex-none rounded bg-border text-center font-mono text-[13px] leading-6 group-aria-pressed:bg-highlight group-aria-pressed:text-[#16181d]">
                {i + 1}
              </span>
              <span className="min-w-0">
                <span className="block text-[15px] leading-snug break-words">{citation.quote}</span>
                <span className="text-[13px] break-words text-muted-foreground">{find(result, i).name}</span>
                {find(result, i).at < 0 && <b className="block text-[13px] font-semibold text-destructive">Not in this source</b>}
              </span>
            </button>
          </li>
        ))}
      </ol>
    </>
  )
}

function How({ result }: { result: Result }) {
  const { gate, queries, pieces, draft, seconds, tokens, cost } = result
  const steps: [string, string, number][] = [
    ['Understand', queries.map((q) => `“${q}”`).join(', '), seconds.understand],
    ...(seconds.account && result.account?.workspace
      ? ([['Check the account', result.account.workspace.name, seconds.account]] as [string, string, number][])
      : []),
    ['Search', `${pieces.length} pieces found`, seconds.search],
    [
      draft.retry === 'done' ? 'Write, twice' : 'Write',
      `${(tokens.write.in + tokens.write.out).toLocaleString('en')} tokens`,
      seconds.write,
    ],
  ]
  const total = steps.reduce((sum, [, , s]) => sum + s, 0)
  let at = 0
  return (
    <>
      <h3 className="mb-3.5 text-xl font-semibold">
        {total.toFixed(1)} seconds, ${cost.toFixed(4)}
      </h3>
      <ol className="space-y-3">
        {steps.map(([name, detail, s]) => {
          const left = at
          at += s
          return (
            <li key={name}>
              <span className="flex justify-between text-[15px]">
                {name}
                <span className="text-muted-foreground">{s.toFixed(1)} s</span>
              </span>
              <small className="block text-[13px] break-words text-muted-foreground">{detail}</small>
              <span
                className="mt-1 block h-2 min-w-0.5 rounded-[2px] bg-foreground"
                style={{ marginLeft: `${(left / (total || 1)) * 100}%`, width: `${(s / (total || 1)) * 100}%` }}
              />
            </li>
          )
        })}
      </ol>
      {gate && (
        <p className="mt-6 text-[15px] break-words">
          <b className="font-semibold">Gate: {gate.allow ? 'allowed' : 'refused'}.</b>{' '}
          <span className="text-muted-foreground">{gate.reason}</span>
        </p>
      )}
      <h3 className="mt-6 mb-1.5 text-[15px] font-semibold">Checks on this draft</h3>
      <ul>
        {draft.checks.map(({ name, problems }) => (
          <li key={name} className="flex justify-between gap-3 border-b py-2 text-[15px]">
            {name}
            <b className={`font-semibold ${problems.length ? 'text-destructive' : ''}`}>{problems.length ? 'Failed' : 'Passed'}</b>
          </li>
        ))}
      </ul>
      {draft.first_problems.length > 0 && (
        <details className="text-[15px]">
          <summary className="cursor-pointer py-3">Why the first try was rejected</summary>
          <ul className="list-disc pl-5 break-words text-muted-foreground">
            {draft.first_problems.map((problem, i) => (
              <li key={i}>{problem}</li>
            ))}
          </ul>
        </details>
      )}
      <h3 className="mt-6 mb-2 text-[15px] font-semibold">Pieces found</h3>
      <ul className="space-y-2">
        {pieces.map((p) => (
          <li key={p.id}>
            <details className="rounded-[10px] bg-background text-sm">
              <summary className="cursor-pointer px-3.5 py-3 break-words">
                {pieceName(p)}
                {p.date && <span className="text-muted-foreground"> · {p.date}</span>}
              </summary>
              <p className="border-t px-3.5 py-2.5 break-words whitespace-pre-wrap">{p.text}</p>
            </details>
          </li>
        ))}
      </ul>
    </>
  )
}

export type Tab = 'proof' | 'account' | 'how'

export function Evidence({ result, index, pick, tab, setTab }: {
  result: Result | null
  index: number
  pick: (index: number) => void
  tab: Tab
  setTab: (tab: Tab) => void
}) {
  const found = result?.account?.investigation
  const shown = tab === 'account' && !found ? 'proof' : tab
  const tabs: [Tab, string][] = [['proof', 'Proof'], ...(found ? ([['account', 'Account']] as [Tab, string][]) : []), ['how', 'How it was made']]
  return (
    <section
      aria-label="Evidence"
      className="sticky bottom-0 max-h-[36vh] min-h-0 overflow-y-auto border-t-2 border-foreground bg-secondary px-5 pt-3 pb-7 md:static md:max-h-none md:border-t-0 md:border-l md:border-border"
    >
      <div className="-mx-2 mb-3.5 flex gap-1 border-b pb-2">
        {tabs.map(([key, name]) => (
          <Button
            key={key}
            variant="ghost"
            aria-pressed={shown === key}
            className="h-11 px-3 text-[15px] aria-pressed:bg-background"
            onClick={() => setTab(key)}
          >
            {name}
          </Button>
        ))}
      </div>
      {!result && <p className="text-muted-foreground">Sources appear here as soon as the draft is written.</p>}
      {result && shown === 'proof' && <Proof result={result} index={index} pick={pick} />}
      {result && found && shown === 'account' && <Account result={result} found={found} />}
      {result && shown === 'how' && <How result={result} />}
    </section>
  )
}
