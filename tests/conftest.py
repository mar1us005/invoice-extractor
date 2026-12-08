from io import BytesIO
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

SAMPLE = Path(__file__).resolve().parents[1] / "samples" / "factura-exemplu.txt"


@pytest.fixture
def sample_text() -> str:
    return SAMPLE.read_text(encoding="utf-8")


@pytest.fixture
def sample_pdf(sample_text) -> bytes:
    """The sample invoice rendered as a real PDF with a text layer."""
    buffer = BytesIO()
    page = canvas.Canvas(buffer, pagesize=A4)
    y = 800
    for line in sample_text.splitlines():
        page.drawString(40, y, line)
        y -= 16
    page.save()
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
