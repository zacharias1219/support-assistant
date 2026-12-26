import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { RATINGS, saveFeedback, type Feedback } from '@/lib'

const LABELS = { good: 'Good', bad: 'Bad', 'sent something else': 'I sent something else', harmful: 'Would do harm' }

export function FeedbackForm({ turn, given }: { turn: string; given: Feedback | null }) {
  const [rating, setRating] = useState(given?.rating ?? null)
  const [reason, setReason] = useState(given?.reason ?? '')
  const [sent, setSent] = useState(given?.sent ?? '')
  const [status, setStatus] = useState(given ? 'Saved' : '')

  async function save() {
    if (!rating) return
    setStatus('Saving')
    const saved = await saveFeedback(turn, { rating, reason, sent: rating === 'good' ? null : sent })
    setStatus(saved ? 'Saved' : 'Not saved. Try again.')
  }

  return (
    <div className="space-y-3 px-5 py-4">
      <div role="group" aria-label="Rate this draft" className="flex flex-wrap items-center gap-2">
        {RATINGS.map((option) => (
          <Button
            key={option}
            variant={rating === option ? 'default' : 'outline'}
            aria-pressed={rating === option}
            className="h-11"
            onClick={() => {
              setRating(option)
              setStatus('')
            }}
          >
            {LABELS[option]}
          </Button>
        ))}
        <span role="status" className="text-sm text-muted-foreground">
          {status}
        </span>
      </div>
      {rating && (
        <>
          <Textarea
            aria-label="Reason"
            placeholder="Why? (optional)"
            maxLength={2000}
            value={reason}
            onChange={(e) => {
              setReason(e.target.value)
              setStatus('')
            }}
          />
          {rating !== 'good' && (
            <Textarea
              aria-label="What you sent"
              placeholder="Paste what you sent instead (optional)"
              maxLength={10000}
              value={sent}
              onChange={(e) => {
                setSent(e.target.value)
                setStatus('')
              }}
            />
          )}
          <Button className="h-11" disabled={status === 'Saved' || status === 'Saving'} onClick={save}>
            Save feedback
          </Button>
        </>
      )}
    </div>
  )
}
