import { useEffect, useRef, useState } from 'react'
import { makeQuiz, messageOf, type Question } from './api'
import { Card } from './Card'
import type { Book } from './store'
import type { Show } from './Study'
import { useAnswers } from './useAnswers'

const SIZE = 5

type Props = { book: Book; onChange: (book: Book) => void; onShow: Show }

export function Quiz({ book, onChange, onShow }: Props) {
  const [questions, setQuestions] = useState<Question[]>([])
  const [at, setAt] = useState(0)
  const [results, setResults] = useState<boolean[]>([])
  const [isMaking, setIsMaking] = useState(false)
  const [problem, setProblem] = useState('')
  const answered = useAnswers(book, onChange)
  const top = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (at) top.current?.scrollIntoView({ block: 'nearest' })
  }, [at])

  const begin = async () => {
    setProblem('')
    let next = book.ready.slice(0, SIZE)
    if (!next.length) {
      setIsMaking(true)
      try {
        next = await makeQuiz(
          book.passages,
          book.cards.map((card) => card.question),
        )
      } catch (error) {
        setProblem(messageOf(error))
        return
      } finally {
        setIsMaking(false)
      }
    }
    setQuestions(next)
    setAt(0)
    setResults([])
  }

  const question = questions[at]
  if (question) {
    return (
      <div ref={top}>
        <Card
          key={question.question}
          question={question}
          place={`Question ${at + 1} of ${questions.length}`}
          nextLabel={at + 1 < questions.length ? 'Next question' : 'See how I did'}
          onAnswer={(wasRight) => {
            setResults([...results, wasRight])
            void answered(question, wasRight)
          }}
          onNext={() => setAt(at + 1)}
          onShow={onShow}
        />
      </div>
    )
  }

  if (isMaking) {
    return (
      <div className="making" role="status">
        <h2>Writing your questions</h2>
        <i />
        <i />
        <i />
      </div>
    )
  }

  const missed = questions.filter((_, index) => !results[index])
  return (
    <div className="start">
      {questions.length > 0 ? (
        <>
          <h2>
            {results.filter(Boolean).length} of {questions.length} right
          </h2>
          <p>{missed.length ? 'The ones you missed come back in 10 minutes, under Review.' : 'All of them come back tomorrow, so they stay with you.'}</p>
          {missed.length > 0 && (
            <ul className="missed">
              {missed.map((item) => (
                <li key={item.question}>
                  <button type="button" className="quote" dir="auto" onClick={() => onShow(item.page, item.quote)}>
                    <span>{item.question}</span>
                    <small>Read page {item.page} again</small>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </>
      ) : (
        <>
          <h2>What do you remember?</h2>
          <p>Five short questions from the whole book. Guessing is fine, because mistakes show you what to read again.</p>
        </>
      )}
      <button type="button" className="big" onClick={begin}>
        {questions.length > 0 ? 'Five more questions' : 'Start the quiz'}
      </button>
      {problem && (
        <p className="problem" role="alert">
          {problem}
        </p>
      )}
    </div>
  )
}
