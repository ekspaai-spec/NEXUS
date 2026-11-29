import re
from dataclasses import dataclass


@dataclass
class ChunkData:
    seq: int
    text: str
    page_start: int
    page_end: int
    token_count: int


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def chunk_pages(
    pages: list[tuple[int, str]], max_words: int = 400
) -> list[ChunkData]:
    paragraphs: list[tuple[int, str]] = []
    for page_number, text in pages:
        for paragraph in _split_paragraphs(text):
            paragraphs.append((page_number, paragraph))

    chunks: list[ChunkData] = []
    current_pages: list[int] = []
    current_parts: list[str] = []
    current_words = 0

    def close_chunk() -> None:
        nonlocal current_pages, current_parts, current_words
        if not current_parts:
            return
        text = "\n\n".join(current_parts)
        chunks.append(
            ChunkData(
                seq=len(chunks),
                text=text,
                page_start=current_pages[0],
                page_end=current_pages[-1],
                token_count=len(text.split()),
            )
        )
        current_pages = []
        current_parts = []
        current_words = 0

    for page_number, paragraph in paragraphs:
        sentences = _SENTENCE_SPLIT.split(paragraph)
        for sentence in sentences:
            sentence_words = len(sentence.split())
            if current_words + sentence_words > max_words and current_parts:
                close_chunk()
            current_parts.append(sentence)
            current_pages.append(page_number)
            current_words += sentence_words
    close_chunk()
    return chunks


def _split_paragraphs(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n", text)
    return [part.strip() for part in parts if part.strip()]
