import { useEffect, useState } from 'react'
import { Desk } from '@/components/desk'
import { PasscodeScreen } from '@/components/passcode-screen'

export default function App() {
  // While it is opening, the desk already loads behind the login page.
  const [door, setDoor] = useState<'unknown' | 'closed' | 'opening' | 'open'>('unknown')

  useEffect(() => {
    fetch('/api/session').then((r) => setDoor(r.ok ? 'open' : 'closed'), () => setDoor('closed'))
  }, [])

  return (
    <>
      {(door === 'opening' || door === 'open') && <Desk onClosed={() => setDoor('closed')} />}
      {(door === 'closed' || door === 'opening') && (
        <PasscodeScreen onOpen={() => setDoor('opening')} onGone={() => setDoor((now) => (now === 'opening' ? 'open' : now))} />
      )}
    </>
  )
}
