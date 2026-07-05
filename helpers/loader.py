from typing import List

from langchain_core.documents import Document

from .pdf import load_pdf as _load_pdf
from .youtube import load_youtube_transcript as _load_youtube


def load_pdf(file_path: str) -> List[Document]:
    """Public interface for PDF loading."""
    try:
        return _load_pdf(file_path)
    except Exception as exc:
        raise ValueError(f"PDF error: {exc}") from exc


def load_youtube_transcript(url: str) -> List[Document]:
    """Public interface for YouTube transcript loading."""
    try:
        return _load_youtube(url)
    except Exception as exc:
        raise ValueError(f"YouTube error: {exc}") from exc
