import { useEffect, useState } from 'react'
import { get } from '@/lib'

/** What a page call answered: undefined while it loads, null when it failed. */
export function useRead<T>(url: string, onClosed: () => void) {
  const [found, setFound] = useState<T | null>()
  const [round, setRound] = useState(0)
  useEffect(() => {
    let left = false
    void get<T>(url).then((answer) => {
      if (left) return
      if (answer === 'closed') onClosed()
      else setFound(answer)
    })
    return () => {
      left = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- onClosed is new on each render
  }, [url, round])
  return [found, () => setRound(round + 1)] as const
}

export function Page({ title, about, children }: { title: string; about: string; children: React.ReactNode }) {
  return (
    <main className="min-h-0 overflow-y-auto">
      <div className="mx-auto max-w-[920px] px-[clamp(18px,3vw,40px)] py-8">
        <h1 className="text-[34px] leading-[1.1] font-semibold tracking-tight">{title}</h1>
        <p className="mt-1.5 mb-7 max-w-[62ch] text-muted-foreground">{about}</p>
        {children}
      </div>
    </main>
  )
}
