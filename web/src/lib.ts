export type Piece = { id: string; kind: string; source: string; date: string | null; text: string }

export type Workspace = { id: string; name: string; plan: string | null }

export type AccountStatus = 'found' | 'refused' | 'unclear' | 'not needed' | 'no email' | 'unknown email' | 'unavailable'

export type Result = {
  gate?: { allow: boolean; reason: string } // drafts from before the gate have none
  account?: { status: AccountStatus; workspace?: Workspace }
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
  seconds: { understand: number; account?: number; search: number; write: number }
  tokens: Record<'understand' | 'write', { in: number; out: number }>
  cost: number
}

export function pieceName(piece: Piece) {
  return piece.kind === 'doc' ? piece.source : `Past conversation ${piece.id}`
}

export const RATINGS = ['good', 'bad', 'sent something else'] as const

export type Feedback = { rating: (typeof RATINGS)[number]; reason: string; sent: string | null }

/** One customer message and its draft. Without an id it could not be saved. */
export type Turn = { id: string | null; message: string; result: Result; feedback: Feedback | null }

export type Conversation = { id: string; title: string }

export type Answer = { turn: Turn; conversation: string } | { choose: Workspace[] } | { problem: string } | { wait: number } | 'closed'

const NO_ANSWER = 'The app did not answer. Your message is still here, so try again.'

const json = (body: unknown) => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

/** What the app answered to a page call, or null when there is no usable answer. */
export async function get<T>(url: string): Promise<T | 'closed' | null> {
  try {
    const r = await fetch(url)
    return r.ok ? await r.json() : r.status === 401 ? 'closed' : null
  } catch {
    return null
  }
}

export async function saveFeedback(turn: string, feedback: Feedback): Promise<boolean> {
  try {
    return (await fetch(`/api/turns/${turn}/feedback`, json(feedback))).ok
  } catch {
    return false
  }
}

export async function requestDraft(asked: {
  message: string
  conversation: string | null
  email: string
  workspace: string | null
}): Promise<Answer> {
  const { message } = asked
  try {
    const r = await fetch('/api/draft', json(asked))
    if (r.ok) {
      const { choose, id, conversation, result } = await r.json()
      if (choose) return { choose }
      return { turn: { id, message, result, feedback: null }, conversation }
    }
    if (r.status === 401) return 'closed'
    if (r.status === 429) return { wait: Number(r.headers.get('Retry-After')) || 60 }
    if (r.status === 503) return { problem: (await r.json()).detail }
    if (r.status === 422) return { problem: 'This message is too long. Paste at most 10,000 characters, and an email of at most 320.' }
  } catch {
    // fall through: no connection, or an answer that is not JSON
  }
  return { problem: NO_ANSWER }
}
