export type Piece = { id: string; kind: string; source: string; date: string | null; text: string }

export type Result = {
  queries: string[]
  pieces: Piece[]
  draft: {
    reply: string
    note: string
    needs: 'kb' | 'account' | 'ops' | 'bug' | null
    confidence: 'high' | 'medium' | 'not sure'
    citations: { id: string; quote: string }[]
    checks: { name: string; problems: string[] }[]
    retry: 'done' | 'unavailable' | null
    first_problems: string[]
  }
  facts: Record<string, string>
  seconds: { understand: number; search: number; write: number }
  tokens: Record<'understand' | 'write', { in: number; out: number }>
  cost: number
}

export function pieceName(piece: Piece) {
  return piece.kind === 'doc' ? piece.source : `Past conversation ${piece.id}`
}

export type Answer = { result: Result } | { problem: string } | { wait: number } | 'closed'

const NO_ANSWER = 'The app did not answer. Your message is still here, so try again.'

export async function requestDraft(message: string): Promise<Answer> {
  try {
    const r = await fetch('/api/draft', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    })
    if (r.ok) return { result: await r.json() }
    if (r.status === 401) return 'closed'
    if (r.status === 429) return { wait: Number(r.headers.get('Retry-After')) || 60 }
    if (r.status === 503) return { problem: (await r.json()).detail }
    if (r.status === 422) return { problem: 'This message is too long. Paste at most 10,000 characters.' }
  } catch {
    // fall through: no connection, or an answer that is not JSON
  }
  return { problem: NO_ANSWER }
}
