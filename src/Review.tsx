import { useState } from 'react'
import { Card } from './Card'
import { dueCards, type Book, type Card as Saved } from './store'
import type { Show } from './Study'
import { timeUntil } from './text'
import { useAnswers } from './useAnswers'

type Props = { book: Book; now: number; onChange: (book: Book) => void; onShow: Show; onQuiz: () => void }

export function Review({ book, now, onChange, onShow, onQuiz }: Props) {
  const [current, setCurrent] = useState<Saved | null>(null)
  const answered = useAnswers(book, onChange)
  const due = dueCards(book, now)

  if (current) {
    const left = due.filter((card) => card.question !== current.question).length
    return (
      <Card
        key={current.question + current.due}
        question={current}
        place={left ? `${left} more after this` : 'The last one for now'}
        nextLabel={left ? 'Next question' : 'Done'}
        onAnswer={(wasRight) => void answered(current, wasRight)}
        onNext={() => setCurrent(due.find((card) => card.question !== current.question) ?? null)}
        onShow={onShow}
      />
    )
  }

  if (due.length) {
    return (
      <div className="start">
        <h2>
          {due.length} {due.length === 1 ? 'question is' : 'questions are'} ready
        </h2>
        <p>You have started to forget these, so this is the best moment to bring them back.</p>
        <button type="button" className="big" onClick={() => setCurrent(due[0])}>
          Start the review
        </button>
      </div>
    )
  }

  const next = [...book.cards].sort((a, b) => a.due.localeCompare(b.due))
  return (
    <div className="start">
      {next.length ? (
        <>
          <h2>Nothing to review yet</h2>
          <p>Each question comes back just before you would forget it.</p>
          <ul className="coming">
            {next.slice(0, 6).map((card) => (
              <li key={card.question}>
                <span dir="auto">{card.question}</span>
                <small>{timeUntil(card.due, now)}</small>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <>
          <h2>Your reviews start here</h2>
          <p>Answer a quiz first. Each question then comes back just before you would forget it.</p>
          <button type="button" className="big" onClick={onQuiz}>
            Go to the quiz
          </button>
        </>
      )}
    </div>
  )
}
