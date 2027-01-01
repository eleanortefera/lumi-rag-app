import { createStore, delMany, get, keys, set } from 'idb-keyval'
import type { BookText, Question, Reply } from './api'

/** A question you have answered, and when it comes back. */
export type Card = Question & { step: number; due: string; wasRight: boolean }
export type Exchange = { question: string; reply: Reply }

export type Book = BookText & {
  id: string
  openedAt: number
  cards: Card[]
  chat: Exchange[]
  /** Questions that are ready but not asked yet. */
  ready: Question[]
  /** Answers written in advance, only in the example. */
  answers: (Reply & { question: string })[]
}

export const SAMPLE = 'sample'

// Everything stays in this browser. A book is kept apart from its file, so saving progress is fast.
const store = createStore('lumi', 'books')
const fileKey = (id: string) => `file:${id}`

export async function listBooks(): Promise<Book[]> {
  const ids = (await keys<string>(store)).filter((key) => !key.startsWith('file:'))
  const books = await Promise.all(ids.map((id) => get<Book>(id, store)))
  return books.filter((book) => book !== undefined).sort((a, b) => b.openedAt - a.openedAt)
}

export async function saveBook(book: Book): Promise<void> {
  await set(book.id, book, store)
}

export async function saveFile(id: string, file: Blob): Promise<void> {
  await set(fileKey(id), file, store)
}

export async function loadFile(id: string): Promise<ArrayBuffer> {
  if (id === SAMPLE) return (await fetch('/sample.pdf')).arrayBuffer()
  const file = await get<Blob>(fileKey(id), store)
  if (!file) throw new Error('The file is gone')
  return file.arrayBuffer()
}

export async function removeBook(id: string): Promise<void> {
  await delMany([id, fileKey(id)], store)
}

export function newBook(id: string, text: BookText, extra: Partial<Book> = {}): Book {
  return { ...text, id, openedAt: Date.now(), cards: [], chat: [], ready: [], answers: [], ...extra }
}

export async function openSample(): Promise<Book> {
  const saved = await get<Book>(SAMPLE, store).catch(() => undefined)
  if (saved) return saved
  const example = (await (await fetch('/sample.json')).json()) as { book: BookText; questions: Question[]; answers: Book['answers'] }
  return newBook(SAMPLE, example.book, { ready: example.questions, answers: example.answers })
}

export function dueCards(book: Book, now = Date.now()): Card[] {
  return book.cards.filter((card) => Date.parse(card.due) <= now).sort((a, b) => a.due.localeCompare(b.due))
}

/** How well each page is known, from 0 to 1. Three right answers in a row fill a page. */
export function knownPages(book: Book): number[] {
  return Array.from({ length: book.pages }, (_, index) => {
    const cards = book.cards.filter((card) => card.page === index + 1)
    return cards.length ? cards.reduce((sum, card) => sum + Math.min(card.step, 3) / 3, 0) / cards.length : 0
  })
}
