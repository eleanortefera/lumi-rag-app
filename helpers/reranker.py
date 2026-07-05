from functools import lru_cache
from typing import List

from langchain_core.documents import Document
from sentence_transformers import CrossEncoder


@lru_cache(maxsize=1)
def _get_reranker() -> CrossEncoder:
    """Load the model only when reranking is first used."""
    return CrossEncoder("cross-encoder/ms-marco-MiniLM-L6-v2")


def rerank(
    query: str,
    documents: List[Document],
    top_n: int = 5,
) -> List[Document]:
    """Rerank documents by semantic relevance to the query."""
    if not documents:
        return []

    pairs = [(query, document.page_content) for document in documents]
    scores = _get_reranker().predict(pairs)

    scored_documents = sorted(
        zip(documents, scores),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    return [
        document
        for document, _score in scored_documents[:top_n]
    ]
