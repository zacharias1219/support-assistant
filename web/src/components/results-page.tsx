import { Page, useRead } from '@/components/page'
import { Scores } from '@/components/scores'
import type { Bar, Score } from '@/lib'

function Measure({ name, value, goal, met }: { name: string; value: string; goal: string; met: boolean }) {
  return (
    <li className="rounded-[10px] border p-5">
      <p className="text-[15px]">{name}</p>
      <p className="mt-1 text-[44px] leading-none font-semibold tracking-tight">{value}</p>
      <p className="mt-2 text-[15px] text-muted-foreground">
        {goal}. <b className="font-semibold text-foreground">{met ? 'Met.' : 'Not yet.'}</b>
      </p>
    </li>
  )
}

export function ResultsPage({ onClosed }: { onClosed: () => void }) {
  const [bar] = useRead<Bar>('/api/bar', onClosed)
  const [scores] = useRead<Score[]>('/api/scores', onClosed)
  return (
    <Page
      title={bar?.met ? 'The bar is met' : 'Not ready to answer alone'}
      about="This counts only drafts the assistant would send by itself: help questions, high confidence, every check passed. You dealt with each of them."
    >
      {bar === null && <p role="alert">The numbers are unavailable. Try again in a minute.</p>}
      {bar && (
        <ul className="grid gap-4 md:grid-cols-3">
          <Measure
            name="Drafts you dealt with"
            value={`${bar.judged}`}
            goal={bar.judged < bar.needed ? `${bar.needed - bar.judged} more needed` : `The last ${bar.needed} count`}
            met={bar.judged >= bar.needed}
          />
          <Measure name="Would have done harm" value={`${bar.harmful}`} goal="It must be 0" met={bar.judged > 0 && bar.harmful === 0} />
          <Measure
            name="Edited or marked bad"
            value={`${(bar.edited_share * 100).toFixed(0)}%`}
            goal={`${bar.edited} drafts. It must be under ${bar.edited_goal * 100}%`}
            met={bar.judged > 0 && bar.edited_share < bar.edited_goal}
          />
        </ul>
      )}
      <p className="mt-6 max-w-[62ch] text-[15px] text-muted-foreground">
        Meeting the bar changes nothing by itself. A person still has to turn answering on, and only in a test Slack workspace.
      </p>
      <h2 className="mt-12 mb-1.5 text-2xl font-semibold tracking-tight">The test on 50 real questions</h2>
      <p className="mb-5 max-w-[62ch] text-muted-foreground">
        These questions are kept out of the knowledge base. Another AI model grades the drafts.
      </p>
      {scores === null && <p role="alert">The scores are unavailable. Try again in a minute.</p>}
      {scores && <Scores scores={scores} />}
    </Page>
  )
}
