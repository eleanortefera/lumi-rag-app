import { useRef, useState, type DragEvent } from 'react'
import { PdfPage } from './PdfPage'
import { dueCards, knownPages, SAMPLE, type Book } from './store'

const QUOTE = 'Pulling an idea out of memory makes the path to it stronger.'

type Props = {
  books: Book[]
  isReading: boolean
  problem: string
  onAdd: (file: File) => void
  onOpen: (book: Book) => void
  onTry: () => void
  onRemove: (id: string) => void
}

export function Home({ books, isReading, problem, onAdd, onOpen, onTry, onRemove }: Props) {
  const picker = useRef<HTMLInputElement>(null)
  const [isOver, setIsOver] = useState(false)

  const drop = (event: DragEvent) => {
    event.preventDefault()
    setIsOver(false)
    const file = event.dataTransfer.files[0]
    if (file && !isReading) onAdd(file)
  }

  return (
    <div
      className={isOver ? 'home over' : 'home'}
      onDragOver={(event) => {
        event.preventDefault()
        setIsOver(true)
      }}
      onDragLeave={(event) => event.currentTarget === event.target && setIsOver(false)}
      onDrop={drop}
    >
      <header>
        <span className="logo">Lumi</span>
        <a href="https://elcreates.com">Made by Eleanor Tefera</a>
      </header>

      <main>
        <section className="pitch">
          <h1>
            Read it once. <span>Remember it.</span>
          </h1>
          <p>Add a PDF from class. Lumi asks you questions about it, shows the sentence behind every answer, and brings back what you forget.</p>
          <div className="actions">
            <button type="button" className="big" onClick={onTry}>
              Try the example
            </button>
            <button type="button" className="big plain" onClick={() => picker.current?.click()} disabled={isReading}>
              {isReading ? 'Reading your PDF…' : 'Add your PDF'}
            </button>
            <input
              ref={picker}
              type="file"
              accept="application/pdf,.pdf"
              hidden
              onChange={({ target }) => {
                if (target.files?.[0]) onAdd(target.files[0])
                target.value = ''
              }}
            />
          </div>
          {problem && (
            <p className="problem" role="alert">
              {problem}
            </p>
          )}

          {books.length > 0 && (
            <ul className="shelf" aria-label="Your books">
              {books.map((book) => {
                const due = dueCards(book).length
                const known = knownPages(book).reduce((sum, page) => sum + page, 0) / book.pages
                return (
                  <li key={book.id}>
                    <button type="button" className="spine" onClick={() => onOpen(book)}>
                      <i style={{ width: `${known * 100}%` }} />
                      <b>{book.title}</b>
                      <small>{due ? `${due} to review` : `${book.pages} ${book.pages === 1 ? 'page' : 'pages'}`}</small>
                    </button>
                    <button type="button" className="remove" onClick={() => onRemove(book.id)} aria-label={`Remove ${book.title}`} title="Remove">
                      ×
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
          <p className="privacy">Your PDF is saved only in this browser. Its text is sent to an AI to write the questions and answers.</p>
        </section>

        <section className="peek" aria-hidden="true">
          <PdfPage book={SAMPLE} page={3} quote={QUOTE} />
          <div className="peek-card">
            <b>Why is a quiz also a way to learn?</b>
            <span>It makes the path to an idea stronger.</span>
            <em>Right</em>
          </div>
        </section>
      </main>
    </div>
  )
}
