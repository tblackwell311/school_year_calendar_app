"""Extract plain text from a calendar source (PDF or HTML bytes)."""
from __future__ import annotations

import io


def pdf_to_text(data: bytes) -> str:
    """Extract text from a PDF, joining all pages."""
    import pdfplumber

    chunks: list[str] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            chunks.append(page.extract_text() or "")
    return "\n".join(chunks)


def html_to_text(data: bytes) -> str:
    """Flatten HTML to readable text, preserving line structure."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(data, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n")


def source_to_text(data: bytes, content_type: str = "", url: str = "") -> str:
    """Dispatch to the right extractor based on content-type / URL."""
    ct = (content_type or "").lower()
    u = (url or "").lower()
    is_pdf = "pdf" in ct or u.endswith(".pdf") or data[:5] == b"%PDF-"
    if is_pdf:
        return pdf_to_text(data)
    return html_to_text(data)
