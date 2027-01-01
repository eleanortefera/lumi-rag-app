import { memo, useEffect, useRef, useState, type FormEvent, type MouseEvent } from 'react'
import { askBook, messageOf, type Reply, type Turn } from './api'
import type { Book } from './store'
import type { Show } from './Study'
import { toHtml } from './text'

type Props = { book: Book; onChange: (book: Book) => void; onShow: Show }

const Answer = memo(function Answer({ reply, onShow }: { reply: Reply; onShow: Show }) {
  const open = (event: MouseEvent) => {
    const number = (event.target as HTMLElement).dataset.source
    const source = reply.sources.find((item) => item.number === Number(number))
    if (source) onShow(source.page, source.quote)
  }
  const html = toHtml(
    reply.answer,
    reply.sources.map((source) => source.number),
  )
  return (
    <div className="answer">
      <div className="words" dir="auto" onClick={open} dangerouslySetInnerHTML={{ __html: html }} />
      {reply.sources.map((source) => (
        <button type="button" className="quote" dir="auto" key={source.number} onClick={() => onShow(source.page, source.quote)}>
          <q>{source.quote}</q>
          <small>
            {source.number}. See it on page {source.page}
          </small>
        </button>
      ))}
    </div>
  )
})

export function Ask({ book, onChange, onShow }: Props) {
  const [text, setText] = useState('')
  const [asking, setAsking] = useState('')
  const [problem, setProblem] = useState('')
  const end = useRef<HTMLDivElement>(null)
  const latest = useRef(book)
  useEffect(() => {
    latest.current = book
  })

  const count = book.chat.length
  useEffect(() => {
    if (count || asking) end.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [count, asking, problem])

  const ask = async (question: string) => {
    if (!question || asking) return
    setProblem('')
    setText('')
    setAsking(question)
    try {
      const ready = book.answers.find((item) => item.question === question)
      const history = book.chat.flatMap<Turn>((item) => [
        { role: 'user', content: item.question },
        { role: 'assistant', content: item.reply.answer },
      ])
      const reply = ready ?? (await askBook(question, history, book.passages))
      onChange({ ...latest.current, chat: [...latest.current.chat, { question, reply }] })
    } catch (error) {
      setProblem(messageOf(error))
      setText(question)
    } finally {
      setAsking('')
    }
  }

  const ideas = book.answers.filter((item) => !book.chat.some((past) => past.question === item.question))
  return (
    <div className="ask">
      <div className="talk">
        {!count && !asking && (
          <div className="start">
            <h2>Ask the book</h2>
            <p>Every answer comes with the sentence it was taken from. If the book doesn't say it, neither do I.</p>
          </div>
        )}
        {book.chat.map((item, index) => (
          <div className="exchange" key={index}>
            <p className="you" dir="auto">
              {item.question}
            </p>
            <Answer reply={item.reply} onShow={onShow} />
          </div>
        ))}
        {asking && (
          <div className="exchange">
            <p className="you" dir="auto">
              {asking}
            </p>
            <p className="looking" role="status">
              Looking in the book
            </p>
          </div>
        )}
        {!asking && ideas.length > 0 && (
          <div className="ideas">
            {ideas.map((item) => (
              <button type="button" key={item.question} onClick={() => ask(item.question)}>
                {item.question}
              </button>
            ))}
          </div>
        )}
        {problem && (
          <p className="problem" role="alert">
            {problem}
          </p>
        )}
        <div ref={end} />
      </div>
      <form
        onSubmit={(event: FormEvent) => {
          event.preventDefault()
          void ask(text.trim())
        }}
      >
        <input value={text} onChange={(event) => setText(event.target.value)} maxLength={900} dir="auto" placeholder="Ask about this book" aria-label="Your question" />
        <button type="submit" disabled={!text.trim() || !!asking} aria-label="Ask">
          ↑
        </button>
      </form>
    </div>
  )
}
