"""One entry point used by the web app and the command line."""
from __future__ import annotations

from datetime import date

from . import ai, rules
from .models import Invoice
from .text import read_text
from .validate import validate

MODES = ("auto", "rules", "ai")


def extract_text(text: str, mode: str = "auto") -> Invoice:
    if mode not in MODES:
        raise ValueError(f"Mod necunoscut: {mode}. Folosește {', '.join(MODES)}.")
    use_ai = mode == "ai" or (mode == "auto" and ai.available())
    invoice = ai.extract(text) if use_ai else rules.extract(text)
    if invoice.date:
        try:
            date.fromisoformat(invoice.date)
        except ValueError:
            invoice.date = ""
    return validate(invoice)


def extract_file(content: bytes, filename: str = "", mode: str = "auto") -> Invoice:
    return extract_text(read_text(content, filename), mode)
