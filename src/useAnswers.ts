import { useEffect, useRef } from 'react'
import { nextReview, type Question } from './api'
import type { Book } from './store'

const DAY = 86_400_000

/** Saves an answer, and asks the coach when the question should come back. */
export function useAnswers(book: Book, onChange: (book: Book) => void) {
  const latest = useRef(book)
  useEffect(() => {
    latest.current = book
  })

  return async (question: Question, wasRight: boolean) => {
    const step = latest.current.cards.find((card) => card.question === question.question)?.step ?? 0
    const review = await nextReview(step, wasRight).catch(() => ({
      step: wasRight ? step + 1 : 0,
      due: new Date(Date.now() + DAY).toISOString(),
    }))
    const { cards, ready } = latest.current
    const next = {
      ...latest.current,
      cards: [...cards.filter((card) => card.question !== question.question), { ...question, ...review, wasRight }],
      ready: ready.filter((item) => item.question !== question.question),
    }
    latest.current = next
    onChange(next)
  }
}
