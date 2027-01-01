import { useCallback, useEffect, useState } from 'react'
import { messageOf, readPdf } from './api'
import { Home } from './Home'
import { listBooks, newBook, openSample, removeBook, saveBook, saveFile, type Book } from './store'
import { Study } from './Study'

export function App() {
  const [books, setBooks] = useState<Book[]>([])
  const [book, setBook] = useState<Book | null>(null)
  const [isReading, setIsReading] = useState(false)
  const [problem, setProblem] = useState('')

  useEffect(() => {
    listBooks()
      .then(setBooks)
      .catch(() => {})
  }, [])

  /** Shows the change at once and keeps it in the browser. A full or private browser may refuse; studying goes on. */
  const keep = useCallback((next: Book) => {
    // An answer can arrive after you left the book. It is saved, but does not pull you back.
    setBook((current) => (current?.id === next.id ? next : current))
    saveBook(next).catch(() => {})
  }, [])

  // The back button of the phone leaves the book, not the website.
  useEffect(() => {
    const back = () => {
      setBook(null)
      listBooks()
        .then(setBooks)
        .catch(() => {})
    }
    window.addEventListener('popstate', back)
    return () => window.removeEventListener('popstate', back)
  }, [])

  const open = (next: Book) => {
    setProblem('')
    const opened = { ...next, openedAt: Date.now() }
    setBook(opened)
    saveBook(opened).catch(() => {})
    history.pushState(null, '')
    scrollTo(0, 0)
  }

  const add = async (file: File) => {
    setProblem('')
    setIsReading(true)
    try {
      const text = await readPdf(file)
      const id = crypto.randomUUID()
      await saveFile(id, file)
      open(newBook(id, text))
    } catch (error) {
      setProblem(messageOf(error))
    } finally {
      setIsReading(false)
    }
  }

  const trySample = async () => {
    try {
      open(await openSample())
    } catch (error) {
      setProblem(messageOf(error))
    }
  }

  const remove = async (id: string) => {
    setBooks(books.filter((item) => item.id !== id))
    await removeBook(id).catch(() => {})
  }

  if (book) return <Study key={book.id} book={book} onChange={keep} onLeave={() => history.back()} />
  return <Home books={books} isReading={isReading} problem={problem} onAdd={add} onOpen={open} onTry={trySample} onRemove={remove} />
}
