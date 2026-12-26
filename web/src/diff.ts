export type Change = { kind: 'same' | 'added' | 'removed'; text: string }

// The server cuts the greeting and the sign-off from what was sent, so they are no change (body() in app/proposals.py).
const GREETING = /^\s*(?:hi|hello|hey|dear|good (?:morning|afternoon))\b[^,.!?\n]{0,30}[,.!?\n]\s*/i
const SIGN_OFF = /\n\s*(?:best|thanks|thank you|cheers|kind regards|regards|warmly)\b[^.!?]{0,40}\s*$/i

/** What was changed from the draft to the reply, word by word. */
export function changes(draft: string, sent: string): Change[] {
  const [a, b] = [draft, sent].map((text) => text.replace(GREETING, '').replace(SIGN_OFF, '').trim().match(/\S+\s*/g) ?? [])
  const same = (i: number, j: number) => a[i].trim() === b[j].trim()
  // The longest run of words that both have, counted from each place to the end.
  const width = b.length + 1
  const longest = new Uint16Array((a.length + 1) * width)
  for (let i = a.length - 1; i >= 0; i--) {
    for (let j = b.length - 1; j >= 0; j--) {
      longest[i * width + j] = same(i, j)
        ? longest[(i + 1) * width + j + 1] + 1
        : Math.max(longest[(i + 1) * width + j], longest[i * width + j + 1])
    }
  }
  const found: Change[] = []
  const add = (kind: Change['kind'], text: string) => {
    const last = found.at(-1)
    if (last?.kind === kind) last.text += text
    else found.push({ kind, text })
  }
  let i = 0
  let j = 0
  while (i < a.length || j < b.length) {
    if (i < a.length && j < b.length && same(i, j)) {
      add('same', b[j++])
      i++
    } else if (j === b.length || (i < a.length && longest[(i + 1) * width + j] >= longest[i * width + j + 1])) add('removed', a[i++])
    else add('added', b[j++])
  }
  return found
}
