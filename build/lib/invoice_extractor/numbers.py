"""Parsing of amounts written the Romanian way (1.234,56) or the English way (1,234.56)."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")
_NUMBER = re.compile(r"-?\d[\d ., ]*\d|-?\d")


def parse_amount(text: str) -> Decimal | None:
    """Return the amount in `text`, or None. The last separator with 1-2 digits after it is the decimal one."""
    if text is None:
        return None
    raw = str(text).strip().replace(" ", "").replace(" ", "")
    if not raw:
        return None
    match = re.search(r"[.,](\d{1,2})$", raw)
    if match:
        whole, decimals = raw[: match.start()], match.group(1)
        whole = re.sub(r"[.,]", "", whole)
        raw = f"{whole}.{decimals}"
    else:
        raw = re.sub(r"[.,]", "", raw)
    try:
        return Decimal(raw)
    except InvalidOperation:
        return None


def find_amounts(text: str) -> list[Decimal]:
    """All amounts in a line of text, left to right."""
    values = []
    for match in _NUMBER.finditer(text):
        value = parse_amount(match.group(0))
        if value is not None:
            values.append(value)
    return values


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT)
