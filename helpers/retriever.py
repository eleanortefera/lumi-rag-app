import re
from typing import Any, Dict, List, Optional

import numpy as np
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableLambda
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import ConfigDict
from rank_bm25 import BM25Okapi

from .reranker import rerank as rerank_documents


def _tokenize(text: str) -> List[str]:
    return re.findall(r"\w+", text.lower())


class _HybridRetrieverWrapper(BaseRetriever):
    """Expose the hybrid search function through LangChain's retriever API."""

    hybrid_retriever_func: Any

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: Any = None,
    ) -> List[Document]:
        return self.hybrid_retriever_func.invoke(query)


class HybridRetriever:
    """In-memory dense + BM25 retriever with optional reranking."""

    def __init__(self) -> None:
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

        self.vectorstore: Optional[FAISS] = None

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            add_start_index=True,
        )

        self.bm25_index: Optional[BM25Okapi] = None
        self.doc_store: Dict[str, Document] = {}

    def ingest_documents(self, documents: List[Document]) -> None:
        """Split, index, and store documents."""
        if not documents:
            raise ValueError("No documents were provided.")

        split_documents = self.text_splitter.split_documents(documents)

        if not split_documents:
            raise ValueError("Document splitting produced no chunks.")

        self._build_bm25_index(split_documents)

        self.vectorstore = FAISS.from_documents(
            documents=split_documents,
            embedding=self.embeddings,
        )

    def get_all_documents(self) -> List[Document]:
        """Return all indexed chunks in their original order."""
        return list(self.doc_store.values())

    def _build_bm25_index(self, documents: List[Document]) -> None:
        self.doc_store = {
            str(index): document
            for index, document in enumerate(documents)
        }

        corpus = [
            _tokenize(document.page_content)
            for document in documents
        ]

        self.bm25_index = BM25Okapi(corpus)

    def get_hybrid_retriever_func(
        self,
        k: int = 4,
        rerank: bool = True,
    ):
        """Return a callable that performs hybrid retrieval."""
        if self.vectorstore is None or self.bm25_index is None:
            raise ValueError(
                "The retriever is not initialized. "
                "Call ingest_documents() first."
            )

        candidate_count = max(k * 2, k)

        dense_retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": candidate_count}
        )

        def hybrid_search(query: str) -> List[Document]:
            dense_results = dense_retriever.invoke(query)

            bm25_scores = self.bm25_index.get_scores(
                _tokenize(query)
            )
            sparse_indices = np.argsort(bm25_scores)[
                -candidate_count:
            ][::-1]

            sparse_results = [
                self.doc_store[str(index)]
                for index in sparse_indices
            ]

            # Preserve result order while removing duplicate text chunks.
            merged_results = list(
                {
                    document.page_content: document
                    for document in dense_results + sparse_results
                }.values()
            )

            if rerank:
                return rerank_documents(
                    query,
                    merged_results,
                    top_n=k,
                )

            return merged_results[:k]

        return hybrid_search

    def get_retriever(
        self,
        k: int = 4,
        rerank: bool = True,
    ) -> BaseRetriever:
        """Return a LangChain-compatible retriever."""
        hybrid_search = self.get_hybrid_retriever_func(
            k=k,
            rerank=rerank,
        )

        return _HybridRetrieverWrapper(
            hybrid_retriever_func=RunnableLambda(hybrid_search)
        )

    def clear(self) -> None:
        """Reset all in-memory indexes."""
        self.vectorstore = None
        self.bm25_index = None
        self.doc_store = {}
