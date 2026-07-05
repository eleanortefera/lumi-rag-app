import os
import re
from typing import List

import yt_dlp
from langchain_core.documents import Document


def _parse_transcript(raw_text: str) -> str:
    """Clean and normalize raw YouTube subtitle text."""
    text = re.sub(r"<[^>]+>", "", raw_text)
    text = re.sub(r"\[.*?\]", "", text)
    text = re.sub(
        r"^Kind:.*?\n",
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"^WEBVTT.*\n",
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"\d{2}:\d{2}:\d{2}\.\d{3}\s+-->\s+"
        r"\d{2}:\d{2}:\d{2}\.\d{3}.*\n",
        "",
        text,
    )

    lines = text.strip().splitlines()
    cleaned_lines = []

    for line in lines:
        clean_line = line.strip().lstrip("> ").strip()

        if (
            clean_line
            and (
                not cleaned_lines
                or cleaned_lines[-1] != clean_line
            )
        ):
            cleaned_lines.append(clean_line)

    final_text = " ".join(cleaned_lines)
    return re.sub(r"\s+", " ", final_text).strip()


def load_youtube_transcript(youtube_url: str) -> List[Document]:
    """Download and clean English YouTube captions."""
    url_pattern = (
        r"^(https?://)?(www\.)?"
        r"(youtube\.com|youtu\.be)/.+"
    )

    if not re.match(url_pattern, youtube_url):
        raise ValueError("Invalid YouTube URL.")

    output_template = "temp_transcript_%(id)s"

    ydl_options = {
        "format": "best",
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["en"],
        "subtitlesformat": "vtt",
        "skip_download": True,
        "quiet": True,
        "ignoreerrors": False,
        "outtmpl": output_template,
    }

    transcript_text = ""
    downloaded_file = None
    video_info = {}

    try:
        with yt_dlp.YoutubeDL(ydl_options) as downloader:
            video_info = downloader.extract_info(
                youtube_url,
                download=False,
            )

            if not video_info:
                raise ValueError(
                    "YouTube did not return video information."
                )

            video_id = video_info.get("id", "default")
            expected_file = (
                f"temp_transcript_{video_id}.en.vtt"
            )

            downloader.download([youtube_url])

            if not os.path.exists(expected_file):
                raise FileNotFoundError(
                    "No English VTT transcript was downloaded. "
                    "Confirm that captions are available."
                )

            downloaded_file = expected_file

            with open(
                downloaded_file,
                "r",
                encoding="utf-8",
            ) as file_handle:
                transcript_text = _parse_transcript(
                    file_handle.read()
                )

    except Exception as exc:
        raise RuntimeError(
            f"Failed to process YouTube video: {exc}"
        ) from exc

    finally:
        if downloaded_file and os.path.exists(downloaded_file):
            os.remove(downloaded_file)

    if not transcript_text:
        raise ValueError(
            "No text could be extracted from the transcript."
        )

    document = Document(
        page_content=transcript_text,
        metadata={
            "source": youtube_url,
            "title": video_info.get(
                "title",
                "Untitled Video",
            ),
            "duration": video_info.get("duration", 0),
            "views": video_info.get("view_count", 0),
            "type": "youtube",
        },
    )

    return [document]
