import { useEffect, useState } from 'react'
import { PasscodeScreen } from '@/components/passcode-screen'
import { PasteScreen } from '@/components/paste-screen'

export default function App() {
  const [open, setOpen] = useState<boolean | null>(null)

  useEffect(() => {
    fetch('/api/session').then((r) => setOpen(r.ok), () => setOpen(false))
  }, [])

  if (open === null) return null
  return open ? <PasteScreen onClosed={() => setOpen(false)} /> : <PasscodeScreen onOpen={() => setOpen(true)} />
}
