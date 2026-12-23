import { useEffect, useState } from 'react'
import { Desk } from '@/components/desk'
import { PasscodeScreen } from '@/components/passcode-screen'

export default function App() {
  const [open, setOpen] = useState<boolean | null>(null)

  useEffect(() => {
    fetch('/api/session').then((r) => setOpen(r.ok), () => setOpen(false))
  }, [])

  if (open === null) return null
  return open ? <Desk onClosed={() => setOpen(false)} /> : <PasscodeScreen onOpen={() => setOpen(true)} />
}
