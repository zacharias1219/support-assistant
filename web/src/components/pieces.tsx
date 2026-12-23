export type Piece = { id: string; kind: string; source: string; date: string | null; text: string }

export type Found = {
  queries: string[]
  pieces: Piece[]
  seconds: { understand: number; search: number }
}

function Step({ name, detail, seconds }: { name: string; detail: string; seconds: string }) {
  return (
    <li className="flex gap-3 border-t py-2">
      <span className="min-w-0 flex-1">
        {name}
        <small className="block break-words text-muted-foreground">{detail}</small>
      </span>
      <small className="text-muted-foreground">{seconds}</small>
    </li>
  )
}

export function Pieces({ found, busy }: { found: Found | null; busy: boolean }) {
  if (busy) return <p className="text-muted-foreground">Reading the message and searching.</p>
  if (!found) return <p className="text-muted-foreground">The steps, the pieces found and the cost appear here.</p>

  const { queries, pieces, seconds } = found
  return (
    <>
      <ol className="mb-6">
        <Step
          name="Understand"
          detail={queries.map((q) => `“${q}”`).join(', ')}
          seconds={`${seconds.understand.toFixed(1)} s`}
        />
        <Step name="Search" detail={`${pieces.length} pieces`} seconds={`${seconds.search.toFixed(1)} s`} />
      </ol>
      <h2 className="mb-2 font-semibold">Pieces found</h2>
      <ul className="space-y-2">
        {pieces.map((p) => (
          <li key={p.id}>
            <details className="rounded-md border bg-background text-sm">
              <summary className="cursor-pointer break-words px-3 py-3">
                {p.kind === 'doc' ? p.source : `Past conversation ${p.id}`}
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
