"""Extraction with a Claude model, through the Anthropic Messages API.

Used only when ANTHROPIC_API_KEY is set. The model returns JSON; the result is then checked with the same
arithmetic validation as the rule-based extractor, so the model's answer is never trusted blindly.
"""
from __future__ import annotations

import json
import os
import re
from decimal import Decimal

import httpx

from .models import Invoice, Line, Party
from .numbers import parse_amount

API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-haiku-5-5"

PROMPT = """Extrage datele din factura de mai jos. Răspunde DOAR cu un obiect JSON, fără alt text, cu forma:
{"number": "", "date": "YYYY-MM-DD", "currency": "MDL",
 "supplier": {"name": "", "fiscal_code": ""}, "buyer": {"name": "", "fiscal_code": ""},
 "lines": [{"description": "", "unit": "", "quantity": "0", "unit_price": "0.00", "vat_rate": "20", "amount": "0.00"}],
 "subtotal": "0.00", "vat": "0.00", "total": "0.00"}
Reguli: copiază valorile exact cum apar; nu calcula și nu inventa nimic; un câmp care lipsește rămâne "" sau null.

FACTURA:
"""


class AIError(RuntimeError):
    pass


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def extract(text: str, client: httpx.Client | None = None) -> Invoice:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise AIError("ANTHROPIC_API_KEY nu este setată.")
    body = {
        "model": os.environ.get("AI_MODEL", DEFAULT_MODEL),
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": PROMPT + text[:60_000]}],
    }
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    http = client or httpx.Client(timeout=60)
    try:
        response = http.post(API_URL, json=body, headers=headers)
    except httpx.HTTPError as error:
        raise AIError(f"Serviciul AI nu răspunde: {error}") from error
    if response.status_code != 200:
        raise AIError(f"Serviciul AI a răspuns cu {response.status_code}.")
    reply = "".join(part.get("text", "") for part in response.json().get("content", []))
    return from_json(_json_object(reply))


def _json_object(reply: str) -> dict:
    match = re.search(r"\{.*\}", reply, re.S)
    if not match:
        raise AIError("Răspunsul AI nu conține JSON.")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as error:
        raise AIError("Răspunsul AI nu este JSON valid.") from error


def from_json(data: dict) -> Invoice:
    def amount(value) -> Decimal | None:
        return None if value in (None, "") else parse_amount(str(value))

    def party(value) -> Party:
        value = value or {}
        return Party(name=str(value.get("name") or ""), fiscal_code=re.sub(r"\D", "", str(value.get("fiscal_code") or "")))

    lines = []
    for row in data.get("lines") or []:
        quantity, price, total = amount(row.get("quantity")), amount(row.get("unit_price")), amount(row.get("amount"))
        if None in (quantity, price, total):
            continue
        lines.append(Line(description=str(row.get("description") or "").strip(), quantity=quantity, unit_price=price,
                          amount=total, unit=str(row.get("unit") or ""), vat_rate=amount(row.get("vat_rate"))))
    return Invoice(
        number=str(data.get("number") or ""), date=str(data.get("date") or ""),
        currency=str(data.get("currency") or "MDL"), supplier=party(data.get("supplier")), buyer=party(data.get("buyer")),
        lines=lines, subtotal=amount(data.get("subtotal")), vat=amount(data.get("vat")), total=amount(data.get("total")),
        source="ai",
    )
