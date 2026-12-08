import json

import httpx
import pytest

from invoice_extractor import ai
from invoice_extractor.service import extract_text

REPLY = {
    "number": "AAA 0001234", "date": "2026-12-05", "currency": "MDL",
    "supplier": {"name": "Alfa Tehnic SRL", "fiscal_code": "1000000000011"},
    "buyer": {"name": "Beta Comert SRL", "fiscal_code": "1000000000022"},
    "lines": [{"description": "Monitor", "unit": "buc", "quantity": "2", "unit_price": "2.500,00", "vat_rate": "20",
               "amount": "5.000,00"}],
    "subtotal": "5000.00", "vat": "1000.00", "total": "6000.00",
}


def client_returning(text: str, status: int = 200, seen: list | None = None) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json={"content": [{"type": "text", "text": text}]})
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_ai_reply_is_parsed_and_validated(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    seen = []
    invoice = ai.extract("factura", client=client_returning("Iată:\n" + json.dumps(REPLY), seen=seen))
    assert invoice.source == "ai" and invoice.number == "AAA 0001234"
    assert str(invoice.lines[0].unit_price) == "2500.00"
    request = seen[0]
    assert request.headers["x-api-key"] == "test-key"
    assert json.loads(request.content)["messages"][0]["content"].endswith("factura")


def test_ai_answer_is_still_checked_by_arithmetic(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    wrong = dict(REPLY, total="9999.00")
    monkeypatch.setattr(ai, "extract", lambda text: ai.from_json(wrong))
    invoice = extract_text("orice", "auto")
    assert invoice.source == "ai"
    assert [issue.code for issue in invoice.issues] == ["total_mismatch"]


def test_ai_errors_are_clear(monkeypatch):
    with pytest.raises(ai.AIError, match="ANTHROPIC_API_KEY"):
        ai.extract("x")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    with pytest.raises(ai.AIError, match="401"):
        ai.extract("x", client=client_returning("", status=401))
    with pytest.raises(ai.AIError, match="JSON"):
        ai.extract("x", client=client_returning("nu stiu"))


def test_auto_mode_uses_rules_without_key(sample_text):
    assert extract_text(sample_text, "auto").source == "rules"
