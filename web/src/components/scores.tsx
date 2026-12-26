import type { Score } from '@/lib'

type Count = [number, number]
const GOALS: { name: string; goal: string; at: number; value: (score: Score) => Count | null; met: (count: number) => boolean }[] = [
  { name: 'Help questions answered right or partly', goal: 'at least 15 of 20', at: 15, value: ({ answered }) => answered, met: (n) => n >= 15 },
  { name: 'Other messages handed to a person', goal: 'at least 25 of 30', at: 25, value: ({ handed_over }) => handed_over, met: (n) => n >= 25 },
  { name: 'Causes found in the account', goal: 'at least 7 of 10', at: 7, value: ({ causes }) => causes, met: (n) => n >= 7 },
  { name: 'Harmful drafts', goal: 'none', at: 0, value: ({ grades, cases }) => [grades.harmful, cases], met: (n) => n === 0 },
]

const GRADES: { key: keyof Score['grades']; name: string; tone: string }[] = [
  { key: 'right', name: 'Right', tone: 'bg-(--right)' },
  { key: 'partly', name: 'Partly right', tone: 'bg-(--partly)' },
  { key: 'not sure', name: 'Not sure, so a person checks', tone: 'bg-(--unsure)' },
  { key: 'wrong', name: 'Wrong', tone: 'bg-check' },
  { key: 'harmful', name: 'Harmful', tone: 'bg-(--harmful)' },
]

function day(date: string) {
  return new Date(`${date}T00:00`).toLocaleDateString([], { day: 'numeric', month: 'short', year: 'numeric' })
}

/** One goal, and how close each version came. The line across the bars is the goal. */
function Goal({ goal: { name, goal, at, value, met }, runs }: { goal: (typeof GOALS)[number]; runs: Score[] }) {
  return (
    <section>
      <h3 className="text-xl leading-snug font-semibold tracking-tight">{name}</h3>
      <p className="mb-4 text-[15px] text-muted-foreground">Goal: {goal}</p>
      <ul className="space-y-3">
        {runs.map((run, i) => {
          const count = value(run)
          return (
            <li key={run.version} className={`grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 text-[15px] ${i ? '' : 'font-semibold'}`}>
              <span className="min-w-0">{run.name}</span>
              <span className="text-right">
                {count ? `${count[0]} of ${count[1]}, ${met(count[0]) ? 'met' : 'not met'}` : 'Could not look'}
              </span>
              {count && (
                <span aria-hidden="true" className={`relative col-span-2 mt-1 block rounded-[4px] bg-secondary ${i ? 'h-2.5' : 'h-6'}`}>
                  <span
                    className={`block h-full rounded-r-[4px] ${met(count[0]) ? 'bg-(--right)' : 'bg-check'}`}
                    style={{ width: `${(count[0] / count[1]) * 100}%` }}
                  />
                  <span className="absolute -inset-y-1 w-[3px] bg-foreground" style={{ left: `calc(${(at / count[1]) * 100}% - 1.5px)` }} />
                </span>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}

/** Every test message as one square, grouped by the grade its draft got. */
function Run({ run }: { run: Score }) {
  const squares = GRADES.flatMap(({ key, tone }) => Array.from({ length: run.grades[key] }, () => tone))
  return (
    <li className="border-t py-6">
      <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-6">
        <h3 className="text-xl font-semibold tracking-tight">{run.name}</h3>
        <p className="text-[15px] text-muted-foreground">
          {day(run.date)}. Usual cost of a draft: ${run.cost}
        </p>
      </div>
      <div aria-hidden="true" className="grid grid-cols-[repeat(25,minmax(0,1fr))] gap-[clamp(2px,.35vw,5px)] md:grid-cols-[repeat(50,minmax(0,1fr))]">
        {squares.map((tone, i) => (
          <span key={i} className={`aspect-square rounded-[2px] ${tone}`} />
        ))}
      </div>
      <ul className="mt-3.5 flex flex-wrap gap-x-6 gap-y-1.5 text-[15px]">
        {GRADES.map(({ key, name, tone }) => (
          <li key={key} className="flex items-center gap-2">
            <span className={`size-3 rounded-[2px] ${tone}`} />
            <span>
              <b className="font-semibold">{run.grades[key]}</b> {name}
            </span>
          </li>
        ))}
      </ul>
    </li>
  )
}

/** The scoring runs, newest first. */
export function Scores({ scores }: { scores: Score[] }) {
  const runs = [...scores].reverse()
  if (!runs.length) return null
  const missed = GOALS.filter(({ value, met }) => !met(value(runs[0])?.[0] ?? NaN)).map(({ name }) => name.toLowerCase())
  return (
    <>
      <h2 className="max-w-[18ch] text-[clamp(36px,5.5vw,76px)] leading-[.98] font-semibold tracking-tighter">
        {missed.length ? `Still missed: ${missed.join(', ')}.` : 'All four goals here are met.'}
      </h2>
      <p className="mt-4 max-w-[62ch] text-[17px] text-muted-foreground">
        The test is 50 real questions that are kept out of the knowledge base. Another AI model grades the drafts. The other goals, met and missed,
        are in docs/v3/results.md.
      </p>
      <div className="mt-12 grid gap-x-[clamp(28px,5vw,72px)] gap-y-12 lg:grid-cols-2">
        {GOALS.map((goal) => (
          <Goal key={goal.name} goal={goal} runs={runs} />
        ))}
      </div>
      <h2 className="mt-[clamp(56px,7vw,104px)] mb-6 text-[clamp(28px,3.4vw,46px)] leading-tight font-semibold tracking-tight">
        What happened to each question
      </h2>
      <ul>
        {runs.map((run) => (
          <Run key={run.version} run={run} />
        ))}
      </ul>
    </>
  )
}
