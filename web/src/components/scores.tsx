import type { Score } from '@/lib'

const GOALS: { name: string; goal: string; value: (score: Score) => string; met: (score: Score) => boolean }[] = [
  {
    name: 'Help questions answered right or partly',
    goal: 'at least 15 of 20',
    value: ({ answered }) => answered.join(' of '),
    met: ({ answered }) => answered[0] >= 15,
  },
  {
    name: 'Other messages handed to a person',
    goal: 'at least 25 of 30',
    value: ({ handed_over }) => handed_over.join(' of '),
    met: ({ handed_over }) => handed_over[0] >= 25,
  },
  {
    name: 'Causes found in the account',
    goal: 'at least 7 of 10',
    value: ({ causes }) => causes?.join(' of ') ?? 'Could not look',
    met: ({ causes }) => causes !== null && causes[0] >= 7,
  },
  {
    name: 'Harmful drafts',
    goal: 'none',
    value: ({ grades, cases }) => `${grades.harmful} of ${cases}`,
    met: ({ grades }) => grades.harmful === 0,
  },
]

const MORE: { name: string; value: (score: Score) => string }[] = [
  { name: 'Right', value: ({ grades }) => `${grades.right}` },
  { name: 'Partly right', value: ({ grades }) => `${grades.partly}` },
  { name: 'Not sure, so a person checks', value: ({ grades }) => `${grades['not sure']}` },
  { name: 'Wrong', value: ({ grades }) => `${grades.wrong}` },
  { name: 'Usual cost of a draft', value: ({ cost }) => `$${cost}` },
]

const CELL = 'border-b py-3 pr-5 align-top'

/** The scoring runs side by side, newest first. */
export function Scores({ scores }: { scores: Score[] }) {
  const runs = [...scores].reverse()
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scores of each version">
      <table className="w-full min-w-[640px] text-left text-[15px]">
        <thead>
          <tr>
            <td className={CELL} />
            {runs.map(({ version, name, date }) => (
              <th key={version} scope="col" className={`${CELL} font-semibold`}>
                {name}
                <span className="block font-normal text-muted-foreground">
                  {new Date(`${date}T00:00`).toLocaleDateString([], { day: 'numeric', month: 'short', year: 'numeric' })}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {GOALS.map(({ name, goal, value, met }) => (
            <tr key={name}>
              <th scope="row" className={`${CELL} font-semibold`}>
                {name}
                <span className="block font-normal text-muted-foreground">Goal: {goal}</span>
              </th>
              {runs.map((run) => (
                <td key={run.version} className={CELL}>
                  {value(run)}
                  <span className="block text-muted-foreground">{met(run) ? 'Met' : 'Not met'}</span>
                </td>
              ))}
            </tr>
          ))}
          {MORE.map(({ name, value }) => (
            <tr key={name}>
              <th scope="row" className={`${CELL} font-normal`}>
                {name}
              </th>
              {runs.map((run) => (
                <td key={run.version} className={CELL}>
                  {value(run)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
