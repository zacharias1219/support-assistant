import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import type { Asked } from '@/lib'

/** The message to draft for. A follow-up keeps its conversation, and the email and workspace given before. */
export function PasteDialog({ start, onSend, onClose }: { start: Asked; onSend: (asked: Asked) => void; onClose: () => void }) {
  const box = useRef<HTMLDialogElement>(null)
  const [message, setMessage] = useState(start.message)
  const [email, setEmail] = useState(start.email)
  const [notice, setNotice] = useState('')

  useEffect(() => box.current?.showModal(), [])

  function send() {
    if (!message.trim()) return setNotice('Paste a message first.')
    if (message.length > 10_000) return setNotice('This message is too long. Paste at most 10,000 characters.')
    onSend({ ...start, message, email, workspace: email === start.email ? start.workspace : null })
  }

  return (
    <dialog
      ref={box}
      onClose={onClose}
      aria-labelledby="paste-title"
      className="m-auto animate-[rise_.35s] w-[min(640px,calc(100%-32px))] rounded-2xl bg-background p-6 text-foreground backdrop:bg-black/50"
    >
      <form
        onSubmit={(e) => {
          e.preventDefault()
          send()
        }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) send()
        }}
      >
        <h2 id="paste-title" className="text-[26px] leading-tight font-semibold tracking-tight">
          {start.conversation ? 'Paste their next message' : 'Paste a customer message'}
        </h2>
        <label htmlFor="message" className="mt-4 mb-1.5 block text-[15px] font-medium">
          Message
        </label>
        <Textarea
          id="message"
          autoFocus
          className="max-h-[45vh] min-h-36 md:text-base"
          value={message}
          onChange={(e) => {
            setMessage(e.target.value)
            setNotice('')
          }}
        />
        <label htmlFor="email" className="mt-3.5 mb-1.5 block text-[15px] font-medium">
          Customer's email, if you want their account checked
        </label>
        <Input
          id="email"
          type="email"
          maxLength={320}
          autoComplete="off"
          className="h-11 md:text-base"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <p role="alert" className="mt-2.5 min-h-5 text-sm text-destructive">
          {notice}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <Button className="h-11 text-[15px]">Write the draft</Button>
          <Button type="button" variant="outline" className="h-11 text-[15px]" onClick={() => box.current?.close()}>
            Cancel
          </Button>
          <span className="hidden text-sm text-muted-foreground md:inline">Ctrl or Cmd with Enter also starts it.</span>
        </div>
      </form>
    </dialog>
  )
}
