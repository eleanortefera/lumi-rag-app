import { useCallback, useEffect, useRef, useState } from 'react'
import { Ask } from './Ask'
import { PdfPage } from './PdfPage'
import { Quiz } from './Quiz'
import { Review } from './Review'
import { dueCards, knownPages, type Book } from './store'

export type Show = (page: number, quote?: string) => void
type Tab = 'quiz' | 'ask' | 'review'

type Props = { book: Book; onChange: (book: Book) => void; onLeave: () => void }

const isPhone = () => matchMedia('(max-width: 900px)').matches

export function Study({ book, onChange, onLeave }: Props) {
  const [tab, setTab] = useState<Tab>('quiz')
  const [place, setPlace] = useState<{ page: number; quote?: string }>({ page: 1 })
  const sheet = useRef<HTMLDialogElement>(null)
  const strip = useRef<HTMLElement>(null)
  const [isSheetOpen, setIsSheetOpen] = useState(false)
  const [now, setNow] = useState(Date.now)
  const due = dueCards(book, now).length
  const known = knownPages(book)

  useEffect(() => {
    const clock = setInterval(() => setNow(Date.now()), 20_000)
    return () => clearInterval(clock)
  }, [])

  useEffect(() => {
    strip.current?.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }, [place.page])

  /** Turns to a page. On a phone it slides up over the questions, unless it is only a hint. */
  const show = useCallback<Show>((page, quote) => {
    setPlace({ page, quote })
    if (isPhone()) {
      sheet.current?.showModal()
      setIsSheetOpen(true)
    }
  }, [])

  const turn = (by: number) => setPlace({ page: Math.min(book.pages, Math.max(1, place.page + by)) })

  const reader = (
    <div className="reader">
      <div className="reader-page">
        <PdfPage book={book.id} page={place.page} quote={place.quote} />
      </div>
      <div className="turner">
        <button type="button" onClick={() => turn(-1)} disabled={place.page === 1} aria-label="Page before">
          ←
        </button>
        <span>
          Page {place.page} of {book.pages}
        </span>
        <button type="button" onClick={() => turn(1)} disabled={place.page === book.pages} aria-label="Next page">
          →
        </button>
      </div>
    </div>
  )

  const shared = { book, onChange, onShow: show }
  return (
    <div className="study">
      <header>
        <button type="button" className="logo" onClick={onLeave} aria-label="Lumi, back to all books">
          Lumi
        </button>
        <h1>{book.title}</h1>
      </header>

      <nav className="strip" ref={strip} aria-label="Pages. They fill up as you learn them.">
        {known.map((share, index) => (
          <button
            type="button"
            key={index}
            onClick={() => show(index + 1)}
            aria-current={place.page === index + 1 ? 'page' : undefined}
            aria-label={`Page ${index + 1}, ${Math.round(share * 100)} percent known`}
          >
            <i style={{ height: `${share * 100}%` }} />
            <span>{index + 1}</span>
          </button>
        ))}
      </nav>

      <div className="desk">
        <div className="beside">{reader}</div>

        <main className="coach">
          <div className="tabs" role="tablist">
            {(['quiz', 'ask', 'review'] as const).map((name) => (
              <button type="button" role="tab" key={name} aria-selected={tab === name} onClick={() => setTab(name)}>
                {{ quiz: 'Quiz me', ask: 'Ask', review: 'Review' }[name]}
                {name === 'review' && due > 0 && <b>{due}</b>}
              </button>
            ))}
          </div>
          {/* All three stay on the page, so an answer you are waiting for is not lost when you look elsewhere. */}
          <div className="panel" role="tabpanel" hidden={tab !== 'quiz'}>
            <Quiz {...shared} />
          </div>
          <div className="panel" role="tabpanel" hidden={tab !== 'ask'}>
            <Ask {...shared} />
          </div>
          <div className="panel" role="tabpanel" hidden={tab !== 'review'}>
            <Review {...shared} now={now} onQuiz={() => setTab('quiz')} />
          </div>
        </main>
      </div>

      <dialog
        ref={sheet}
        className="page-sheet"
        aria-label="Page"
        onClose={() => setIsSheetOpen(false)}
        onClick={(event) => event.target === event.currentTarget && sheet.current?.close()}
      >
        {isSheetOpen && reader}
        <button type="button" className="big" onClick={() => sheet.current?.close()}>
          Close the page
        </button>
      </dialog>
    </div>
  )
}
