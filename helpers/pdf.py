import os
from typing import List

import pypdf
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from pypdf.errors import PdfReadError


def load_pdf(file_path: str) -> List[Document]:
    """Load a PDF and add source metadata."""
    if not os.path.exists(file_path):
        raise ValueError(f"File not found: {file_path}")

    if os.path.getsize(file_path) == 0:
        raise ValueError("PDF is empty (0 bytes).")

    try:
        with open(file_path, "rb") as file_handle:
            pypdf.PdfReader(file_handle)

        loader = PyPDFLoader(file_path)
        documents = loader.load()

        if not documents:
            raise ValueError("No readable text was found in the PDF.")

        for document in documents:
            document.metadata.update(
                {
                    "source": os.path.basename(file_path),
                    "type": "pdf",
                    "pages": len(documents),
                }
            )

        return documents

    except PdfReadError as exc:
        raise ValueError("The PDF is corrupted or invalid.") from exc
    except Exception as exc:
        raise ValueError(f"PDF processing failed: {exc}") from exc
