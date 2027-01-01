export type Passage = { id: number; page: number; text: string }
export type BookText = { title: string; pages: number; passages: Passage[] }
export type Source = { number: number; page: number; quote: string }
export type Reply = { found: boolean; answer: string; sources: Source[] }
export type Question = {
  kind: 'choice' | 'open'
  question: string
  options: string[]
  answer: string
  why: string
  page: number
  quote: string
}
export type Grade = { verdict: 'right' | 'almost' | 'wrong'; feedback: string }
export type Turn = { role: 'user' | 'assistant'; content: string }

const SORRY: Record<string, string> = {
  not_pdf: 'This is not a PDF. Save it as a PDF first, then add it.',
  damaged: "I can't open this PDF. Try saving it again, or choose another one.",
  locked: 'This PDF has a password. Save a copy without one, then add that.',
  no_text: 'This PDF is made of pictures, so I find no text to read. Try one where you can select the words.',
  too_big: 'This PDF is too big. I can read files up to 4 MB.',
  too_long: 'This PDF is too long. I can read up to 150 pages, so try one chapter.',
  busy: 'The free AI is busy right now. Wait a minute, then try again.',
  slow_down: 'That was a lot of questions at once. Wait a minute, then try again.',
  not_ready: 'The AI is not connected yet. The example still works without it.',
  offline: "I can't reach the internet. Check your connection, then try again.",
  failed: 'That did not work. Try again.',
}

/** An error whose message can be shown as it is. */
export class LumiError extends Error {
  constructor(code: string) {
    super(SORRY[code] ?? SORRY.failed)
  }
}

export function messageOf(error: unknown): string {
  return error instanceof LumiError ? error.message : SORRY.failed
}

async function post<T>(path: string, body: FormData | object): Promise<T> {
  const isForm = body instanceof FormData
  let answer: Response
  try {
    answer = await fetch(`/api/${path}`, {
      method: 'POST',
      headers: isForm ? undefined : { 'Content-Type': 'application/json' },
      body: isForm ? body : JSON.stringify(body),
    })
  } catch {
    throw new LumiError('offline')
  }
  const data = await answer.json().catch(() => null)
  if (!answer.ok || !data) throw new LumiError(answer.status === 413 ? 'too_big' : (data?.error ?? 'failed'))
  return data as T
}

export function readPdf(file: File): Promise<BookText> {
  if (file.size > 4_000_000) return Promise.reject(new LumiError('too_big'))
  const form = new FormData()
  form.append('file', file)
  return post('read', form)
}

export function askBook(question: string, history: Turn[], passages: Passage[]): Promise<Reply> {
  return post('ask', { question, history: history.slice(-6), passages })
}

export async function makeQuiz(passages: Passage[], alreadyAsked: string[]): Promise<Question[]> {
  const { questions } = await post<{ questions: Question[] }>('quiz', {
    passages,
    already_asked: alreadyAsked.slice(-40).map((question) => question.slice(0, 300)),
  })
  return questions
}

export function gradeAnswer({ question, answer: expected, quote }: Question, answer: string): Promise<Grade> {
  return post('grade', { question, expected, quote, answer })
}

export function nextReview(step: number, wasRight: boolean): Promise<{ step: number; due: string }> {
  return post('review', { step, was_right: wasRight })
}
