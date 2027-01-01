import * as pdfjs from 'pdfjs-dist/legacy/build/pdf.mjs'
import workerUrl from 'pdfjs-dist/legacy/build/pdf.worker.min.mjs?url'
import type { PDFDocumentProxy, PDFPageProxy } from 'pdfjs-dist'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { loadFile } from './store'

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl

type Mark = { left: number; top: number; width: number; height: number }
type Letter = { item: number; at: number }

let opened: { id: string; pdf: Promise<PDFDocumentProxy> } | null = null

/** Keeps the last book open, so turning a page is quick. */
function openPdf(id: string): Promise<PDFDocumentProxy> {
  if (opened?.id !== id) {
    void opened?.pdf.then((pdf) => pdf.loadingTask.destroy()).catch(() => {})
    opened = { id, pdf: loadFile(id).then((data) => pdfjs.getDocument({ data }).promise) }
  }
  return opened.pdf
}

const ruler = document.createElement('canvas').getContext('2d')!

/** Finds the quote in the words of the page and measures where its lines are, in parts of the page. */
async function findMarks(page: PDFPageProxy, quote: string): Promise<Mark[]> {
  const view = page.getViewport({ scale: 1 })
  const { items } = await page.getTextContent()
  const lines = items.filter((item) => 'str' in item)
  let text = ''
  const letters: Letter[] = []
  lines.forEach((line, item) => {
    let at = 0
    for (const letter of line.str) {
      for (const plain of letter.normalize('NFKC').toLowerCase()) {
        if (!/[\p{L}\p{N}]/u.test(plain)) continue
        text += plain
        for (let unit = 0; unit < plain.length; unit++) letters.push({ item, at })
      }
      at += letter.length
    }
  })
  const wanted = quote.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')
  const start = wanted ? text.indexOf(wanted) : -1
  if (start < 0) return []

  const touched = new Map<number, { from: number; to: number }>()
  for (const { item, at } of letters.slice(start, start + wanted.length)) {
    const range = touched.get(item)
    if (range) range.to = at + 1
    else touched.set(item, { from: at, to: at + 1 })
  }
  return [...touched].map(([item, { from, to }]) => {
    const { str, width, transform } = lines[item]
    const [x, y] = view.convertToViewportPoint(transform[4], transform[5])
    const size = Math.hypot(transform[2], transform[3])
    // The page's own letters are not available here, so measure with similar ones.
    ruler.font = '40px "Atkinson Hyperlegible Next Variable", sans-serif'
    const share = (end: number) => (ruler.measureText(str.slice(0, end)).width / (ruler.measureText(str).width || 1)) * width * view.scale
    return {
      left: (x + share(from) - size * 0.12) / view.width,
      top: (y - size * 0.92) / view.height,
      width: (share(to) - share(from) + size * 0.24) / view.width,
      height: (size * 1.28) / view.height,
    }
  })
}

/** One page of the real PDF, with a sentence marked the way you would do it by hand. */
export function PdfPage({ book, page, quote }: { book: string; page: number; quote?: string }) {
  const sheet = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const [shape, setShape] = useState(0.7048)
  const [marks, setMarks] = useState<{ key: string; list: Mark[] }>({ key: '', list: [] })
  const [isBroken, setIsBroken] = useState(false)
  const key = `${book}/${page}/${quote ?? ''}`

  useEffect(() => {
    let isOver = false
    let drawing: ReturnType<PDFPageProxy['render']> | null = null
    let drawnWidth = 0

    const draw = async () => {
      const width = sheet.current?.clientWidth ?? 0
      if (!width || Math.abs(width - drawnWidth) < 2) return
      drawnWidth = width
      const source = await (await openPdf(book)).getPage(page)
      if (isOver || !canvas.current) return
      const full = source.getViewport({ scale: 1 })
      setShape(full.width / full.height)
      const view = source.getViewport({ scale: (width / full.width) * Math.min(window.devicePixelRatio, 2.5) })

      // Draw out of sight first, so the page never flashes white.
      const draft = document.createElement('canvas')
      draft.width = view.width
      draft.height = view.height
      drawing?.cancel()
      drawing = source.render({ canvas: draft, viewport: view })
      await drawing.promise
      if (isOver || !canvas.current) return
      canvas.current.width = draft.width
      canvas.current.height = draft.height
      canvas.current.getContext('2d')!.drawImage(draft, 0, 0)
      setIsBroken(false)
    }
    const redraw = () =>
      draw().catch((error: Error) => {
        if (!isOver && error.name !== 'RenderingCancelledException') setIsBroken(true)
      })
    const watcher = new ResizeObserver(redraw)
    if (sheet.current) watcher.observe(sheet.current)
    return () => {
      isOver = true
      watcher.disconnect()
      drawing?.cancel()
    }
  }, [book, page])

  useEffect(() => {
    if (!quote) return
    let isOver = false
    openPdf(book)
      .then((pdf) => pdf.getPage(page))
      .then((source) => findMarks(source, quote))
      .then((list) => !isOver && setMarks({ key, list }))
      .catch(() => {})
    return () => {
      isOver = true
    }
  }, [book, page, quote, key])

  return (
    <div className="sheet" ref={sheet} style={{ aspectRatio: shape }}>
      <canvas ref={canvas} role="img" aria-label={`Page ${page}`} />
      {quote &&
        marks.key === key &&
        marks.list.map((mark, index) => (
          <i
            key={`${key}${index}`}
            className="mark"
            style={
              {
                left: `${mark.left * 100}%`,
                top: `${mark.top * 100}%`,
                width: `${mark.width * 100}%`,
                height: `${mark.height * 100}%`,
                '--order': index,
              } as CSSProperties
            }
          />
        ))}
      {isBroken && <p className="broken">This page can't be shown. The questions still work.</p>}
    </div>
  )
}
