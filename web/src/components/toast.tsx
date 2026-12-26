import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

export type Notice = { text: string; rate?: (rating: 'good' | 'bad', reason: string) => Promise<boolean>; action?: [string, () => void] }

const PLAIN = 'h-11 bg-transparent text-white hover:bg-white/15 hover:text-white'

/** What just happened, how good the draft was, and the way back. Give it a key, so that each notice starts fresh. */
export function Toast({ notice, onClose }: { notice: Notice; onClose: () => void }) {
  const [text, setText] = useState(notice.text)
  const [step, setStep] = useState<'ask' | 'why' | 'done'>(notice.rate ? 'ask' : 'done')
  const [why, setWhy] = useState('')

  async function rate(rating: 'good' | 'bad', reason: string) {
    const saved = await notice.rate!(rating, reason)
    setText(saved ? (reason ? 'Saved with your reason.' : `Saved as a ${rating} draft.`) : 'The rating was not saved. Try again.')
    if (saved) setStep(rating === 'bad' && !reason ? 'why' : 'done')
  }

  return (
    <div
      role="status"
      className="fixed bottom-5 animate-[rise_.35s] left-1/2 z-10 flex w-[min(660px,calc(100%-24px))] -translate-x-1/2 flex-wrap items-center gap-2 rounded-xl border border-[#4a4f5b] bg-[#16181d] py-2.5 pr-2.5 pl-4.5 text-white"
    >
      <span className="flex-[1_1_200px] text-[15px]">{text}</span>
      {step === 'ask' && (
        <>
          <Button className="h-11 bg-white text-[#16181d] hover:bg-white/85" onClick={() => rate('good', '')}>
            Good draft
          </Button>
          <Button className="h-11 bg-white text-[#16181d] hover:bg-white/85" onClick={() => rate('bad', '')}>
            Bad draft
          </Button>
        </>
      )}
      {step === 'why' && (
        <form
          className="flex flex-[1_1_260px] gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (why.trim()) void rate('bad', why)
          }}
        >
          <Input
            autoFocus
            aria-label="What was wrong?"
            placeholder="What was wrong?"
            maxLength={2000}
            className="h-11 bg-white text-[#16181d]"
            value={why}
            onChange={(e) => setWhy(e.target.value)}
          />
          <Button className="h-11 bg-white text-[#16181d] hover:bg-white/85">Save</Button>
        </form>
      )}
      {notice.action && (
        <Button variant="ghost" className={PLAIN} onClick={notice.action[1]}>
          {notice.action[0]}
        </Button>
      )}
      <Button variant="ghost" className={`${PLAIN} w-11 text-xl`} aria-label="Dismiss" onClick={onClose}>
        ×
      </Button>
    </div>
  )
}
