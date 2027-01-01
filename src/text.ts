import DOMPurify from 'dompurify'
import { marked } from 'marked'

/**
 * Turns an answer into safe HTML. AI text is never trusted: only plain
 * formatting is kept, and [1] becomes a button that opens the page.
 */
export function toHtml(answer: string, numbers: number[]): string {
  const page = DOMPurify.sanitize(marked.parse(answer, { async: false, breaks: true }), {
    ALLOWED_TAGS: ['p', 'br', 'ul', 'ol', 'li', 'strong', 'em', 'code', 'sub', 'sup'],
    ALLOWED_ATTR: [],
    RETURN_DOM_FRAGMENT: true,
  }) as DocumentFragment
  const walker = document.createTreeWalker(page, NodeFilter.SHOW_TEXT)
  const texts: Text[] = []
  while (walker.nextNode()) texts.push(walker.currentNode as Text)

  for (const text of texts) {
    const parts = text.data.split(/\[(\d+)\]/)
    if (parts.length === 1) continue
    text.replaceWith(
      ...parts.map((part, index) => {
        if (index % 2 === 0) return part
        if (!numbers.includes(Number(part))) return ''
        const button = document.createElement('button')
        button.type = 'button'
        button.className = 'cite'
        button.dataset.source = part
        button.textContent = part
        button.ariaLabel = `Show source ${part}`
        return button
      }),
    )
  }
  const box = document.createElement('div')
  box.append(page)
  return box.innerHTML
}

/** "in 3 days", in plain words. */
export function timeUntil(due: string, now = Date.now()): string {
  const minutes = Math.max(1, Math.round((Date.parse(due) - now) / 60_000))
  if (minutes < 60) return `in ${minutes} ${minutes === 1 ? 'minute' : 'minutes'}`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `in ${hours} ${hours === 1 ? 'hour' : 'hours'}`
  const days = Math.round(hours / 24)
  return days === 1 ? 'tomorrow' : `in ${days} days`
}
