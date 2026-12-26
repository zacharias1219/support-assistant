export type Piece = { id: string; kind: string; source: string; date: string | null; text: string }

export type Workspace = { id: string; name: string; plan: string | null }

export type AccountStatus = 'found' | 'refused' | 'unclear' | 'not needed' | 'no email' | 'unknown email' | 'unavailable'

export type Finding = { text: string; about: 'asked' | 'other'; evidence: string[]; problems: string[] }

/** What was found in the customer's account, what was read, and what was left. */
export type Investigation = {
  now: string | null // how far the account data goes
  findings: Finding[]
  unknown: string
  stopped: string | null
  not_checked: Record<string, string>[]
  steps: { asked: Record<string, string>; rows: number | null; seconds: number }[]
  limits: { lookups: number; calls: number }
  evidence: Record<string, unknown> // the raw rows, by the name a finding cites them with
  lookups: number
}

/** One sentence of a draft, with the words of the source that say it. */
export type Claim = { text: string; source: string | null; quote: string | null; problem: string | null }

export type Result = {
  gate?: { allow: boolean; reason: string } // drafts from before the gate have none
  account?: { status: AccountStatus; workspace?: Workspace; investigation?: Investigation }
  queries: string[]
  problems?: { question: string; needs: 'kb' | 'account' | 'ops' | 'bug' }[] // older drafts have none
  pieces: Piece[]
  draft: {
    reply: string
    note: string
    needs: 'kb' | 'account' | 'ops' | 'bug' | null
    confidence: 'high' | 'medium' | 'not sure'
    citations: { id: string; quote: string; question?: number }[] // question counts from 1
    checks: { name: string; problems: string[] }[]
    retry: 'done' | 'unavailable' | null
    first_problems: string[]
    claims?: Claim[] | null // null when the check could not run; older drafts have none
  }
  handover?: { who: string; why: string; found: string[]; missing: string[]; report?: string | null } | null // older drafts have none
  facts: Record<string, string>
  seconds: { understand: number; account?: number; search: number; write: number }
  tokens: Record<'understand' | 'write', { in: number; out: number }>
  cost: number
}

/** What Proof can show: the draft's citations, then one for each checked sentence. */
export function proofs({ draft }: Result) {
  return [...draft.citations, ...(draft.claims ?? []).map(({ source, quote }) => ({ id: source ?? '', quote: quote ?? '' }))]
}

/** docs/billing-and-invoices.md#Refunds becomes "Billing and invoices: Refunds". */
export function pieceName(piece: Piece) {
  if (piece.kind !== 'doc') return `Past conversation ${piece.id}`
  const [file, heading] = piece.source.replace(/^.*\//, '').split(/\.md#?/)
  const page = file.replace(/-/g, ' ').replace(/^(csv|faq|.)/, (start) => start.toUpperCase())
  return heading && heading !== page ? `${page}: ${heading}` : page
}

/** plan.growth.price becomes "Growth price". */
export function factName(id: string) {
  const words = id.replace(/^plan\./, '').replace(/[._]/g, ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}

export const RATINGS = ['good', 'bad', 'sent something else', 'harmful'] as const

export type Feedback = { rating: (typeof RATINGS)[number]; reason: string; sent: string | null }

/** One customer message and its draft. Without an id it could not be saved. */
export type Turn = { id: string | null; message: string; result: Result; feedback: Feedback | null }

/** Why a draft can be sent, or not yet. */
type Judged = { needs: Result['draft']['needs']; confidence: Result['draft']['confidence']; failed: boolean }

export type Conversation = Judged & {
  id: string
  title: string
  updated: string
  finished: string | null
  workspace: string | null
}

export type State = 'ready' | 'check' | 'person'

export function stateOf({ needs, confidence, failed }: Judged): State {
  if (needs === 'ops' || needs === 'bug') return 'person'
  // An account question is only sure when the account was looked at and the cause was found.
  return (needs === 'kb' || needs === 'account') && confidence !== 'not sure' && !failed ? 'ready' : 'check'
}

export function judged(result: Result): Judged {
  const { needs, confidence, checks } = result.draft
  return { needs, confidence, failed: checks.some((check) => check.problems.length > 0) }
}

export type Answer = { turn: Turn; conversation: string } | { choose: Workspace[] } | { problem: string } | { wait: number } | 'closed'

const NO_ANSWER = 'The app did not answer. Your message is still here, so try again.'

const json = (body: unknown, method = 'POST') => ({
  method,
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

export async function saveFinished(conversation: string, finished: boolean): Promise<boolean> {
  try {
    return (await fetch(`/api/conversations/${conversation}/finished`, json({ finished }, 'PUT'))).ok
  } catch {
    return false
  }
}

export type Proposal = {
  turn: string
  kind: 'card' | 'case' // a card for the knowledge base, or a practice case
  question: string
  draft: string
  sent: string | null
  reason: string
  warnings: string[]
  state: 'waiting' | 'accepted' | 'rejected'
}

export type Contradiction = { card: string; source: string; used: boolean; fact: string; value: string; says: string }

export type Bar = {
  judged: number
  needed: number
  harmful: number
  edited: number
  edited_share: number
  edited_goal: number
  met: boolean
}

/** One scoring run on the 50 test questions that the assistant has never seen. */
export type Score = {
  name: string
  date: string
  version: string
  cases: number
  grades: Record<'right' | 'partly' | 'not sure' | 'wrong' | 'harmful', number>
  answered: [number, number]
  handed_over: [number, number]
  causes: [number, number] | null // null when the version could not look into accounts
  cost: number
}

export async function decide(turn: string, state: Proposal['state']): Promise<boolean> {
  try {
    return (await fetch(`/api/proposals/${turn}`, json({ state }, 'PUT'))).ok
  } catch {
    return false
  }
}

export type Asked = { message: string; conversation: string | null; email: string; workspace: string | null }

/** Which step the server is at with a draft, or null when it does not say. */
export async function stepOf(progress: string): Promise<string | null> {
  try {
    const r = await fetch(`/api/progress/${progress}`)
    return r.ok ? (await r.json()).step : null
  } catch {
    return null
  }
}

export async function requestDraft(asked: Asked, progress: string): Promise<Answer> {
  const { message } = asked
  try {
    const r = await fetch('/api/draft', json({ ...asked, progress }))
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

/** Letters on the login page: made-up questions, each with a line from Larkline's own help pages. Anyone can see that
 *  page, so nothing about a customer or a colleague belongs here. */
export const LETTERS = [
  {
    question: 'Our campaign stopped. Will it start by itself?',
    proof: 'Campaigns never resume by themselves after an automatic pause.',
    answer: 'Open the campaign and press Resume.',
  },
  {
    question: 'Can my co-founder be an Owner too?',
    proof: 'One Owner per workspace.',
    answer: 'An Admin can do almost everything an Owner can.',
  },
  {
    question: 'Why is my mailbox disconnected?',
    proof: 'Changing your mailbox password disconnects the sender.',
    answer: 'Open Senders and press Reconnect.',
  },
  {
    question: 'How big can my file of leads be?',
    proof: 'Up to 10,000 rows and 5 MB per file.',
    answer: 'Split a larger file into parts.',
  },
  {
    question: 'When does my upgrade start?',
    proof: 'Upgrades apply immediately.',
    answer: 'You pay the prorated difference.',
  },
]
