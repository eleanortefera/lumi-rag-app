import { useEffect, useRef, useState, type FormEvent } from 'react'
import { gradeAnswer, type Question } from './api'
import type { Show } from './Study'

type Result = { verdict: 'right' | 'almost' | 'wrong'; feedback: string }

const WORDS = { right: 'Right', almost: 'Almost', wrong: 'Not yet' }

type Props = {
  question: Question
  place: string
  nextLabel: string
  onAnswer: (wasRight: boolean) => void
  onNext: () => void
  onShow: Show
}

/** One question: answer it, see why, and look at the sentence that proves it. */
export function Card({ question, place, nextLabel, onAnswer, onNext, onShow }: Props) {
  const [picked, setPicked] = useState('')
  const [written, setWritten] = useState('')
  const [isMarking, setIsMarking] = useState(false)
  const [mustMark, setMustMark] = useState(false)
  const [result, setResult] = useState<Result | null>(null)

  const end = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (result || mustMark) end.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [result, mustMark])

  const finish = (next: Result) => {
    setMustMark(false)
    setResult(next)
    // Where the page lies next to the question, the sentence is marked right away.
    if (matchMedia('(min-width: 901px)').matches) onShow(question.page, question.quote)
    onAnswer(next.verdict === 'right')
  }

  const pick = (option: string) => {
    setPicked(option)
    finish({ verdict: option === question.answer ? 'right' : 'wrong', feedback: question.why })
  }

  const check = async (event: FormEvent) => {
    event.preventDefault()
    if (!written.trim() || isMarking) return
    setIsMarking(true)
    try {
      finish(await gradeAnswer(question, written))
    } catch {
      setMustMark(true) // Without the AI, you compare the answers yourself.
    } finally {
      setIsMarking(false)
    }
  }

  return (
    <article className="card">
      <p className="place">{place}</p>
      <h2 dir="auto">{question.question}</h2>

      {question.kind === 'choice' ? (
        <div className="options">
          {question.options.map((option) => (
            <button
              type="button"
              key={option}
              dir="auto"
              disabled={!!result}
              className={result ? (option === question.answer ? 'is-right' : option === picked ? 'is-wrong' : 'is-rest') : ''}
              onClick={() => pick(option)}
            >
              <span>{option}</span>
              {result && option === question.answer && <em>Right answer</em>}
              {result && option === picked && option !== question.answer && <em>You chose this</em>}
            </button>
          ))}
        </div>
      ) : (
        <form onSubmit={check}>
          <textarea
            value={written}
            onChange={(event) => setWritten(event.target.value)}
            rows={3}
            dir="auto"
            maxLength={900}
            readOnly={!!result || mustMark || isMarking}
            placeholder="Answer in your own words"
            aria-label="Your answer"
          />
          {!result && !mustMark && (
            <button type="submit" className="big" disabled={!written.trim() || isMarking}>
              {isMarking ? 'Checking…' : 'Check my answer'}
            </button>
          )}
        </form>
      )}

      {mustMark && (
        <div className="result">
          <p dir="auto">
            A good answer: <b>{question.answer}</b>
          </p>
          <p>Did you have the main idea?</p>
          <div className="actions">
            <button type="button" className="big" onClick={() => finish({ verdict: 'right', feedback: question.why })}>
              Yes, I had it
            </button>
            <button type="button" className="big plain" onClick={() => finish({ verdict: 'wrong', feedback: question.why })}>
              Not yet
            </button>
          </div>
        </div>
      )}

      {result && (
        <div className={`result ${result.verdict}`} role="status">
          <h3>{WORDS[result.verdict]}</h3>
          <p dir="auto">{result.feedback}</p>
          {question.kind === 'open' && result.verdict !== 'right' && (
            <p dir="auto">
              A good answer: <b>{question.answer}</b>
            </p>
          )}
          <button type="button" className="quote" dir="auto" onClick={() => onShow(question.page, question.quote)}>
            <q>{question.quote}</q>
            <small>See it on page {question.page}</small>
          </button>
          <button type="button" className="big" onClick={onNext}>
            {nextLabel}
          </button>
        </div>
      )}
      <div ref={end} />
    </article>
  )
}
