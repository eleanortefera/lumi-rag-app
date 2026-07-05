# Lumi - Your AI-Powered Study Assistant

Lumi is a Retrieval-Augmented Generation (RAG) application built with Streamlit and LangChain. It allows users to create a personalized knowledge base from study materials such as PDF files and YouTube videos, then ask questions and receive detailed, source-backed answers with AI-generated analysis.

## Repository

[View the previous project on GitHub](https://github.com/duduBmoon21/naive-rag-system)

## Screenshot

![Lumi Screenshot](https://github.com/eleanortefera/lumi-rag-app/blob/main/ScreenShots/2.png)
*The screenshot above shows the Lumi application interface.*

---

## Features

- **Multi-Source Ingestion:** Upload multiple PDF files or provide YouTube video URLs to build a knowledge base.
- **Collection Management:** Organize documents into separate collections for different subjects or topics.
- **Hybrid Search:** Combines dense vector search using FAISS with sparse keyword search using BM25.
- **Relevance Reranking:** Uses a Cross-Encoder model to rerank retrieved documents before sending context to the language model.
- **Interactive Chat Interface:** Provides a familiar chat interface with conversation history.
- **Dual-Response System:**
  - **From Your Materials:** Generates an answer based strictly on the uploaded documents.
  - **Lumi's Analysis:** Provides a separate AI-generated analysis with deeper explanations and connections.
- **Source-Backed Answers:** Displays expandable references to the exact text chunks used to generate each answer.
- **Manual Chunk Selection:** Allows users to select specific text chunks for more targeted questions.
- **Configurable Retrieval:** Lets users adjust the number of retrieved documents and enable or disable reranking from the sidebar.

---

## Tech Stack

- **Frontend:** Streamlit
- **LLM Orchestration:** LangChain
- **LLM Provider:** Groq
- **Language Models:** Llama 3 models
- **Embeddings and Reranking:** Hugging Face Sentence-Transformers
- **Vector Store:** FAISS
- **Sparse Retrieval:** rank-bm25
- **PDF Loading:** PyPDF
- **YouTube Processing:** yt-dlp

---

## Getting Started

Follow the steps below to set up and run the project locally.

### 1. Prerequisites

Make sure Python is installed on your computer.

```bash
python --version
```

### 2. Clone the Repository

```bash
git clone Ghttps://github.com/eleanortefera/lumi-rag-app
cd lumi-rag-app
```

### 3. Create a Virtual Environment

Using a virtual environment is recommended to keep project dependencies isolated.

#### Windows

```bash
python -m venv venv
.\venv\Scripts\activate
```

#### macOS or Linux

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

This project requires a Groq API key.

1. Create a file named `.env` in the root directory of the project.
2. Create an API key from the [Groq Console](https://console.groq.com).
3. Add the API key to the `.env` file:

```env
GROQ_API_KEY="gsk_YourSecretKeyGoesHere"
```

Do not commit your real `.env` file or API key to GitHub.

### 6. Run the Application

```bash
streamlit run app.py
```

The application should open automatically in your default web browser.

---

## Usage Guide

### Uploading Materials

#### PDF Files

- Drag and drop PDF files into the upload area.
- You can also browse and select files from your computer.
- Each file can be up to 200 MB.
- Text-based PDF files work best.

#### YouTube Videos

- Paste a YouTube video URL into the provided field.
- The video must have accessible English captions or subtitles.

### Processing Materials

1. Add your PDF files or YouTube URLs.
2. Click **Process Materials**.
3. Follow the processing progress shown in the application.

### Asking Questions

After the materials are processed, enter a question in the chat interface.

Example:

> **Question:** What is Retrieval-Augmented Generation?
>
> **Lumi's Answer**
>
> **From Your Sources**
>
> RAG, or Retrieval-Augmented Generation, is an AI framework that retrieves information from an external knowledge base before generating an answer.
>
> *Source: `lecture_notes.pdf`, page 3*
>
> **Lumi's Analysis**
>
> A RAG system works like an open-book exam for an AI model. Instead of relying only on information learned during training, it searches the uploaded materials for relevant information before creating a response. This can reduce hallucinations and improve the reliability of answers.

### Starting a New Session

Click **Start New Session** to clear the current documents, questions, and conversation history.

---

## Technical Architecture

### Workflow Diagram

```mermaid
flowchart TD
    A[User Query] --> B[Hybrid Retrieval]

    subgraph B [Two-Path Retrieval]
        C[FAISS Vector Store<br/>Dense Semantic Search]
        D[BM25 Index<br/>Sparse Keyword Search]
    end

    C --> E[Merge and Deduplicate Results]
    D --> E

    E --> F{Reranker Enabled?}
    F -- Yes --> G[Cross-Encoder Reranking]
    F -- No --> H[Use Initial Ranking]

    G --> I[Select Top-K Chunks]
    H --> I

    I --> J[Pass Context to QA Chain]
    J --> K[Generate Source-Based Answer]
    J --> L[Generate Lumi Analysis]
```

### Main Components

- **Streamlit Interface:** Handles user input, uploads, configuration, and result display.
- **Document Loaders:** Extract text from PDF files and YouTube transcripts.
- **Text Chunking:** Splits extracted text into smaller searchable sections.
- **FAISS Retrieval:** Finds semantically similar chunks using vector embeddings.
- **BM25 Retrieval:** Finds relevant chunks using keyword matching.
- **Hybrid Retrieval:** Combines FAISS and BM25 results.
- **Cross-Encoder Reranker:** Reorders retrieved chunks according to semantic relevance.
- **Top-K Selection:** Selects the most relevant chunks for answer generation.
- **LangChain QA Chain:** Passes the selected context to the language model.
- **Groq LLM:** Generates the final source-based answer and Lumi analysis.

---

## Troubleshooting

| Issue | Solution |
|---|---|
| No captions are available | Use a YouTube video with accessible English subtitles or captions. |
| PDF extraction fails | Confirm that the PDF contains selectable text and is not only scanned images. |
| Groq API error | Check the API key in the `.env` file and confirm that the Groq account has available quota. |
| `streamlit` is not recognized | Activate the virtual environment and run `pip install -r requirements.txt` again. |
| Module not found | Confirm that the virtual environment is active and all dependencies are installed. |
| Application does not open | Open the local Streamlit address shown in the terminal. |

---

## Frequently Asked Questions

### Can I use private YouTube videos?

Only videos with captions that can be accessed by the application are supported.

### What PDF formats are supported?

Text-based PDF documents are supported. Scanned or image-only PDF files may require OCR before they can be processed.

### How can I improve answer quality?

Upload related and well-structured materials, use clear questions, and enable reranking when better relevance is needed.

### Does Lumi answer only from uploaded materials?

Lumi separates its response into a source-based answer and an additional analysis section. The source-based section should rely on the uploaded materials.

### Is my Groq API key stored in the repository?

It should not be. Keep the API key inside the local `.env` file and ensure `.env` is included in `.gitignore`.

---

## Project Structure

```text
naive-rag-system/
├── helpers/
│   ├── chain.py
│   ├── loader.py
│   ├── reranker.py
│   ├── retriever.py
│   └── youtube.py
├── ScreenShots/
│   └── 1.png
├── .env.example
├── .gitignore
├── app.py
├── README.md
└── requirements.txt
```

### File Descriptions

- `helpers/chain.py`: Defines the LangChain QA and analysis chains.
- `helpers/loader.py`: Loads and processes PDF documents.
- `helpers/reranker.py`: Handles Cross-Encoder reranking.
- `helpers/retriever.py`: Implements hybrid retrieval using FAISS and BM25.
- `helpers/youtube.py`: Loads and processes YouTube transcripts.
- `.env.example`: Shows the required environment variable format.
- `app.py`: Contains the main Streamlit application.
- `requirements.txt`: Lists the required Python packages.
- `README.md`: Contains the project documentation.

---

## Contributing

Contributions are welcome.

1. Fork the repository.
2. Create a feature branch:

```bash
git checkout -b feature/your-feature
```

3. Make and test your changes.
4. Commit the changes:

```bash
git commit -m "Add new feature"
```

5. Push the branch:

```bash
git push origin feature/your-feature
```

6. Open a pull request on GitHub.

---

## License

This project is licensed under the MIT License.

---

## Report Issues

Report bugs, request features, or submit questions through [GitHub Issues](https://github.com/eleanortefera/lumi-rag-app/issues).
