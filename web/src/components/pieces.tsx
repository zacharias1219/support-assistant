import { pieceName, type Result } from '@/lib'

function Step({ name, detail, seconds }: { name: string; detail: string; seconds?: number }) {
  return (
    <li className="flex gap-3 border-t py-2">
      <span className="min-w-0 flex-1">
        {name}
        <small className="block break-words text-muted-foreground">{detail}</small>
      </span>
      {seconds !== undefined && <small className="text-muted-foreground">{seconds.toFixed(1)} s</small>}
    </li>
  )
}

export function Pieces({ result, busy }: { result: Result | null; busy: boolean }) {
  if (busy) return <p className="text-muted-foreground">Reading the message, searching and writing.</p>
  if (!result) return <p className="text-muted-foreground">The steps, the pieces found and the cost appear here.</p>

  const { gate, account, queries, pieces, draft, seconds, tokens, cost } = result
  const total = seconds.understand + (seconds.account ?? 0) + seconds.search + seconds.write
  const written = tokens.write.in + tokens.write.out
  return (
    <>
      <ol>
        {gate && <Step name={gate.allow ? 'Gate: allowed' : 'Gate: refused'} detail={gate.reason} />}
        <Step name="Understand" detail={queries.map((q) => `“${q}”`).join(', ')} seconds={seconds.understand} />
        {account && (
          <Step
            name={account.status === 'found' ? 'Account' : 'Account: not checked'}
            detail={account.workspace ? `${account.workspace.name}, ${account.workspace.plan ?? 'no plan'}` : account.status}
            seconds={seconds.account}
          />
        )}
        <Step name="Search" detail={`${pieces.length} pieces`} seconds={seconds.search} />
        <Step name={draft.retry === 'done' ? 'Write, twice' : 'Write'} detail={`${written.toLocaleString('en')} tokens`} seconds={seconds.write} />
        <li className="border-t py-2">
          Checks
          <ul className="text-sm">
            {draft.checks.map(({ name, problems }) => (
              <li key={name} className="flex gap-3">
                <span className="flex-1 text-muted-foreground">{name}</span>
                <b className={problems.length ? 'text-destructive' : 'text-good-foreground'}>
                  {problems.length ? 'fail' : 'pass'}
                </b>
              </li>
            ))}
          </ul>
          {draft.first_problems.length > 0 && (
            <details className="text-sm">
              <summary className="cursor-pointer py-3">Why the first try was rejected</summary>
              <ul className="list-disc break-words pl-5 text-muted-foreground">
                {draft.first_problems.map((problem, i) => (
                  <li key={i}>{problem}</li>
                ))}
              </ul>
            </details>
          )}
        </li>
      </ol>
      <p className="mb-6 border-t py-2 text-sm">
        Total {total.toFixed(1)} s, ${cost.toFixed(4)}
      </p>
      <h2 className="mb-2 font-semibold">Pieces found</h2>
      <ul className="space-y-2">
        {pieces.map((p) => (
          <li key={p.id}>
            <details className="rounded-md border bg-background text-sm">
              <summary className="cursor-pointer break-words px-3 py-3">
                {pieceName(p)}
                {p.date && <span className="text-muted-foreground"> · {p.date}</span>}
              </summary>
              <p className="whitespace-pre-wrap break-words border-t px-3 py-2">{p.text}</p>
            </details>
          </li>
        ))}
      </ul>
    </>
  )
}
