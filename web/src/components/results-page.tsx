import { useRead } from '@/components/page'
import { Scores } from '@/components/scores'
import type { Bar, Score } from '@/lib'

const WIDE = 'mx-auto w-full max-w-[1240px] px-[clamp(18px,4vw,56px)]'

function Condition({ name, value, goal, met }: { name: string; value: string; goal: string; met: boolean }) {
  return (
    <li className="border-t-2 border-current pt-4">
      <p className="text-[clamp(52px,7vw,96px)] leading-none font-semibold tracking-tighter">{value}</p>
      <h2 className="mt-3 text-lg leading-snug font-semibold">{name}</h2>
      <p className="mt-0.5 text-[15px]">
        {goal}. <b className="font-semibold">{met ? 'Met.' : 'Not yet.'}</b>
      </p>
    </li>
  )
}

/** Whether the assistant may answer alone. One mark stands for each draft that has to be dealt with. */
function Alone({ bar }: { bar: Bar }) {
  return (
    <>
      <div
        role="img"
        aria-label={`${bar.judged} of ${bar.needed} drafts dealt with`}
        className="mt-10 grid grid-cols-[repeat(50,minmax(0,1fr))] gap-[clamp(1px,.25vw,4px)] md:grid-cols-[repeat(100,minmax(0,1fr))]"
      >
        {Array.from({ length: bar.needed }, (_, i) => (
          <span key={i} className={`h-[clamp(9px,1.7vw,22px)] rounded-[2px] bg-current ${i < bar.judged ? '' : 'opacity-20'}`} />
        ))}
      </div>
      <ul className="mt-10 grid gap-x-8 gap-y-9 md:grid-cols-3">
        <Condition
          name="Drafts you dealt with"
          value={`${bar.judged}`}
          goal={bar.judged < bar.needed ? `${bar.needed - bar.judged} more needed` : `The last ${bar.needed} count`}
          met={bar.judged >= bar.needed}
        />
        <Condition name="Would have done harm" value={`${bar.harmful}`} goal="It must be 0" met={bar.judged > 0 && bar.harmful === 0} />
        <Condition
          name="Edited or marked bad"
          value={`${(bar.edited_share * 100).toFixed(0)}%`}
          goal={`${bar.edited} drafts. It must be under ${bar.edited_goal * 100}%`}
          met={bar.judged > 0 && bar.edited_share < bar.edited_goal}
        />
      </ul>
    </>
  )
}

export function ResultsPage({ onClosed }: { onClosed: () => void }) {
  const [bar] = useRead<Bar>('/api/bar', onClosed)
  const [scores] = useRead<Score[]>('/api/scores', onClosed)
  return (
    <main className="min-h-0 overflow-y-auto">
      <section className={`py-[clamp(32px,5vw,72px)] ${!bar ? 'bg-secondary' : bar.met ? 'bg-primary text-primary-foreground' : 'bg-check text-[#16181d]'}`}>
        <div className={WIDE}>
          <h1 className="max-w-[11ch] text-[clamp(44px,8vw,112px)] leading-[.92] font-semibold tracking-tighter">
            {bar ? (bar.met ? 'The bar is met.' : 'Not ready to answer alone.') : 'Results'}
          </h1>
          <p className="mt-5 max-w-[60ch] text-[17px]">
            This counts only drafts the assistant would send by itself: help questions, high confidence, every check passed. You dealt with
            each of them.
          </p>
          {bar === null && (
            <p role="alert" className="mt-6 font-semibold">
              The numbers are unavailable. Try again in a minute.
            </p>
          )}
          {bar && <Alone bar={bar} />}
          <p className="mt-10 max-w-[60ch] text-[15px]">
            Meeting the bar changes nothing by itself. A person still has to turn answering on, and only in a test Slack workspace.
          </p>
        </div>
      </section>
      <section className={`${WIDE} py-[clamp(40px,6vw,88px)]`}>
        {scores === null && <p role="alert">The scores are unavailable. Try again in a minute.</p>}
        {scores && <Scores scores={scores} />}
      </section>
    </main>
  )
}
