"""Rule-based extraction for invoices in the usual Moldovan/Romanian layout. Works offline, without AI."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from .models import Invoice, Line, Party
from .numbers import find_amounts, parse_amount

_NUMBER = re.compile(r"(?:seria\s+([A-Z]{2,4})\s*)?(?:nr\.?|număr(?:ul)?)\s*[:.]?\s*([A-Z]{0,4}\s?\d{3,})", re.I)
_DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")
_FISCAL = re.compile(r"(?:cod\s+fiscal|idno|c\.?f\.?)\s*[:.]?\s*(\d{4,16})", re.I)
_CURRENCY = re.compile(r"\b(MDL|EUR|USD|RON|lei)\b", re.I)
_LINE = re.compile(r"^\s*(\d{1,3})[.)]?\s+(.+)$")
_UNITS = {"buc", "buc.", "bucăți", "pcs", "set", "kg", "m", "l", "ore", "h"}

TOTAL_LABELS = {
    "subtotal": ("total fără tva", "total fara tva", "valoare fără tva", "subtotal"),
    "vat": ("tva", "suma tva", "total tva"),
    "total": ("total de plată", "total de plata", "total cu tva", "total general", "de plată"),
}


def extract(text: str) -> Invoice:
    invoice = Invoice(source="rules")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    invoice.number = _invoice_number(text)
    invoice.date = _invoice_date(text)
    currency = _CURRENCY.search(text)
    if currency:
        invoice.currency = "MDL" if currency.group(1).lower() == "lei" else currency.group(1).upper()
    invoice.supplier = _party(lines, ("furnizor", "vânzător", "vanzator", "prestator"))
    invoice.buyer = _party(lines, ("cumpărător", "cumparator", "beneficiar", "client"))
    invoice.lines = [line for line in (_line(raw) for raw in lines) if line]
    for raw in lines:
        _total(raw, invoice)
    return invoice


def _invoice_number(text: str) -> str:
    match = _NUMBER.search(text)
    if not match:
        return ""
    series, number = match.group(1), match.group(2).replace(" ", "")
    return f"{series} {number}" if series else number


def _invoice_date(text: str) -> str:
    for day, month, year in _DATE.findall(text):
        try:
            return date(int(year), int(month), int(day)).isoformat()
        except ValueError:
            continue
    return ""


def _party(lines: list[str], labels: tuple[str, ...]) -> Party:
    """The name after the label and the first fiscal code in the next few lines."""
    for index, raw in enumerate(lines):
        lowered = raw.lower()
        label = next((item for item in labels if lowered.startswith(item)), None)
        if not label:
            continue
        name = raw[len(label):].lstrip(" :.-").strip()
        party = Party(name=name)
        for nearby in lines[index : index + 4]:
            code = _FISCAL.search(nearby)
            if code:
                party.fiscal_code = code.group(1)
                break
        return party
    return Party()


def _line(raw: str) -> Line | None:
    """A table row: position, description, [unit], quantity, unit price, [VAT %], amount."""
    if "|" in raw:
        cells = [cell.strip() for cell in raw.strip("|").split("|")]
        if not cells or not cells[0].rstrip(".").isdigit():
            return None
        raw = " ".join(cells)
    match = _LINE.match(raw)
    if not match:
        return None
    body = match.group(2)
    vat_rate = None
    vat_match = re.search(r"(\d{1,2})\s*%", body)
    if vat_match:
        vat_rate = Decimal(vat_match.group(1))
        body = body[: vat_match.start()] + body[vat_match.end():]
    numbers = list(re.finditer(r"\d[\d., ]*", body))
    if len(numbers) < 3:
        return None
    quantity_m, price_m, amount_m = numbers[-3:]
    quantity, price, amount = (parse_amount(m.group(0)) for m in (quantity_m, price_m, amount_m))
    if None in (quantity, price, amount) or quantity <= 0:
        return None
    head = body[: quantity_m.start()].strip()
    unit = ""
    words = head.split()
    if words and words[-1].lower() in _UNITS:
        unit = words.pop()
    description = " ".join(words).strip(" -")
    if not description:
        return None
    return Line(description=description, quantity=quantity, unit_price=price, amount=amount, unit=unit, vat_rate=vat_rate)


def _total(raw: str, invoice: Invoice) -> None:
    lowered = raw.lower()
    amounts = find_amounts(raw.split(":", 1)[-1]) if ":" in raw else find_amounts(raw)
    if not amounts:
        return
    value = amounts[-1]
    if any(lowered.startswith(label) for label in TOTAL_LABELS["subtotal"]):
        invoice.subtotal = value
    elif any(lowered.startswith(label) for label in TOTAL_LABELS["total"]):
        invoice.total = value
    elif any(lowered.startswith(label) for label in TOTAL_LABELS["vat"]):
        invoice.vat = value
