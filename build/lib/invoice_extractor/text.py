"""Reading the text of an invoice from PDF or plain text files."""
from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader


class UnreadableDocument(ValueError):
    pass


def read_text(content: bytes, filename: str = "") -> str:
    """Text of a PDF (text layer) or of a UTF-8 text file. Scanned PDFs without text are rejected."""
    if content[:5] == b"%PDF-" or filename.lower().endswith(".pdf"):
        try:
            reader = PdfReader(BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as error:  # pypdf raises many different errors for broken files
            raise UnreadableDocument(f"PDF-ul nu poate fi citit: {error}") from error
        if not text.strip():
            raise UnreadableDocument("PDF-ul nu are text (este scanat). Folosește modul AI sau un OCR înainte.")
        return text
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise UnreadableDocument("Fișierul nu este PDF și nici text UTF-8.") from error
