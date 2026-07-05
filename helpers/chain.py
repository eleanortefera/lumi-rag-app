import os
from typing import Any, Dict, List

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_groq import ChatGroq

load_dotenv()


IDENTITY_PROMPT = PromptTemplate.from_template(
    """
Is the user asking about your identity, name, or purpose?
Answer only YES or NO.

User question:
{question}
""".strip()
)

GREETING_PROMPT = PromptTemplate.from_template(
    """
Is the user only giving a simple greeting such as hi, hello, or hey?
Answer only YES or NO.

User question:
{question}
""".strip()
)

CONTEXT_PROMPT = PromptTemplate.from_template(
    """
Answer the question strictly from the supplied study-material context.

Rules:
- Do not invent facts that are absent from the context.
- Clearly say when the context does not contain the answer.
- Keep the response clear and directly relevant.

Context:
{context}

Question:
{question}
""".strip()
)

ANALYSIS_PROMPT = PromptTemplate.from_template(
    """
Analyze the supplied study-material context to help answer the question.

Rules:
- Base the analysis on the context.
- You may explain implications or relationships, but label uncertainty.
- Do not claim unsupported facts.

Context:
{context}

Question:
{question}
""".strip()
)


def _message_text(message: Any) -> str:
    """Return text from a LangChain chat-model response."""
    content = getattr(message, "content", message)
    return str(content).strip()


def _documents_to_context(documents: List[Document]) -> str:
    if not documents:
        return "No relevant study-material context was retrieved."

    return "\n\n".join(
        f"[Source chunk {index + 1}]\n{document.page_content}"
        for index, document in enumerate(documents)
    )


def build_chain(retriever: Any, llm: Any = None) -> RunnableLambda:
    """
    Build a runnable QA workflow.

    The retriever must support:
        retriever.invoke(query: str) -> list[Document]
    """
    if llm is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is missing. Add it to the .env file."
            )

        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            max_tokens=2048,
        )

    def classify(prompt: PromptTemplate, question: str) -> bool:
        response = llm.invoke(
            prompt.format_prompt(question=question)
        )
        return _message_text(response).upper().startswith("YES")

    def classify_and_route(inputs: Dict[str, Any]) -> Dict[str, Any]:
        question = str(inputs.get("query", "")).strip()

        if not question:
            raise ValueError("The question cannot be empty.")

        if classify(IDENTITY_PROMPT, question):
            return {
                "identity_response": True,
                "answer": "I'm Lumi, your study assistant powered by retrieval-augmented generation.",
                "source_documents": [],
            }

        if classify(GREETING_PROMPT, question):
            return {
                "identity_response": True,
                "answer": "Hello I'm Lumi. Ask me a question about your uploaded materials.",
                "source_documents": [],
            }

        # Retrieve once. The original code retrieved three times for one question.
        documents = retriever.invoke(question)
        context = _documents_to_context(documents)

        context_answer = _message_text(
            llm.invoke(
                CONTEXT_PROMPT.format_prompt(
                    context=context,
                    question=question,
                )
            )
        )

        analysis_answer = _message_text(
            llm.invoke(
                ANALYSIS_PROMPT.format_prompt(
                    context=context,
                    question=question,
                )
            )
        )

        return {
            "identity_response": False,
            "context_answer": context_answer,
            "analysis_answer": analysis_answer,
            "source_documents": documents,
        }

    # This return was missing in the original file.
    return RunnableLambda(classify_and_route)
