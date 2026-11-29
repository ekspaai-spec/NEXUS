import io

from pypdf import PdfReader


def extract_pages(filename: str, content: bytes) -> list[tuple[int, str]]:
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix == "pdf":
        return _extract_pdf(content)
    if suffix == "txt":
        return _extract_txt(content)
    if suffix == "docx":
        return _extract_docx(content)
    raise ValueError(f"desteklenmeyen dosya türü: {suffix}")


def _extract_pdf(content: bytes) -> list[tuple[int, str]]:
    reader = PdfReader(io.BytesIO(content))
    pages: list[tuple[int, str]] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append((index, text))
    return pages


def _extract_txt(content: bytes) -> list[tuple[int, str]]:
    text = content.decode("utf-8", errors="replace")
    return [(1, text)]


def _extract_docx(content: bytes) -> list[tuple[int, str]]:
    import docx

    document = docx.Document(io.BytesIO(content))
    text = "\n\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text)
    return [(1, text)]

