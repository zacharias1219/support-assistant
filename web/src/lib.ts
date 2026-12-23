export type Piece = { id: string; kind: string; source: string; date: string | null; text: string }

export type Result = {
  gate?: { allow: boolean; reason: string } // drafts from before the gate have none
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

export const RATINGS = ['good', 'bad', 'sent something else'] as const

export type Feedback = { rating: (typeof RATINGS)[number]; reason: string; sent: string | null }

/** One customer message and its draft. Without an id it could not be saved. */
export type Turn = { id: string | null; message: string; result: Result; feedback: Feedback | null }

export type Conversation = { id: string; title: string }

export type Answer = { turn: Turn; conversation: string } | { problem: string } | { wait: number } | 'closed'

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

export async function requestDraft(message: string, conversation: string | null): Promise<Answer> {
  try {
    const r = await fetch('/api/draft', json({ message, conversation }))
    if (r.ok) {
      const { id, conversation, result } = await r.json()
      return { turn: { id, message, result, feedback: null }, conversation }
    }
    if (r.status === 401) return 'closed'
    if (r.status === 429) return { wait: Number(r.headers.get('Retry-After')) || 60 }
    if (r.status === 503) return { problem: (await r.json()).detail }
    if (r.status === 422) return { problem: 'This message is too long. Paste at most 10,000 characters.' }
  } catch {
    // fall through: no connection, or an answer that is not JSON
  }
  return { problem: NO_ANSWER }
}
