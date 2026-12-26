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
  return [found, () => setRound((before) => before + 1)] as const
}

