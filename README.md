# Lumi

A study coach. Add a PDF from class: Lumi asks you questions about it, shows the sentence behind every answer, and brings back what you forget.

**[Try it here](https://lumi-rag-app.vercel.app/)**, no account needed.

[![Lumi marks the sentence that proves an answer](docs/lumi.png)](https://lumi-rag-app.vercel.app/)

## What it does

- **Quiz me:** five questions from your PDF, with the proof highlighted on the real page
- **Ask:** answers only from the book, with links to the exact sentences. When the book doesn't say it, neither does Lumi
- **Review:** every question comes back later. Right answers wait longer (1, 3, 7, 16, 35 days), wrong ones return in 10 minutes
- The page numbers fill with yellow as you learn
- An example book with ready questions, so you can try it without an account

## How it works

The Python part (FastAPI, in `lumi/`) does the thinking and stores nothing:

| File | Job |
|---|---|
| `reader.py` | Reads the PDF, drops headers and footers, cuts it into short passages, and checks quotes |
| `search.py` | BM25 search written from scratch, with word endings and a bonus for word pairs |
| `coach.py` | Prompts, and the checks on everything the AI sends back |
| `llm.py` | Groq (`openai/gpt-oss-120b`) first, Google Gemini when Groq is busy |
| `schedule.py` | Decides when a question comes back |

**The AI has to prove it.** Every answer and every quiz question needs a quote. `find_proof` looks for that quote in the PDF. If it isn't there, the source or the question is thrown away.

The page (React and TypeScript, in `src/`) shows the PDF and keeps your books in your own browser.

## Is the search any good?

Measured on [SQuAD 1.1](https://rajpurkar.github.io/SQuAD-explorer/): 10,570 questions written by people, 48 articles, about 43 passages in each.

| The right passage is | |
|---|---|
| the first result | 83.0% |
| in the first 3 | 93.2% |
| in the first 6, which is what the AI gets to read | 96.4% |

These numbers are for the search only, in English, not for the AI's answers. Run it yourself: `python -m evals.search`

## Run it on your computer

```bash
pip install -r requirements-dev.txt
npm install

export GROQ_API_KEY=your-key      # free at console.groq.com
export GEMINI_API_KEY=your-key    # optional, the backup

uvicorn lumi.web:app --reload     # the Python part
npm run dev                       # the page, in a second terminal
```

Tests: `pytest`, `ruff check .` and `npm run lint`

## Put it online

Every change on `main` is tested and built, and the ready app is saved in the `live` branch. On cPanel, clone that branch and add it in Setup Python App with `server.py` as the startup file, `application` as the entry point, and the keys above as environment variables.

## Limits

PDFs up to 4 MB and 150 pages, with real text in them (not photos of pages). The free AI plans allow a limited number of questions a day.

Made by [Eleanor Tefera](https://elcreates.com)
