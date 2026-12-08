"""Data model for an extracted invoice."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal


@dataclass
class Party:
    name: str = ""
    fiscal_code: str = ""


@dataclass
class Line:
    description: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal
    unit: str = ""
    vat_rate: Decimal | None = None


@dataclass
class Issue:
    """A problem found during validation. `level` is "error" or "warning"."""

    level: str
    code: str
    message: str


@dataclass
class Invoice:
    number: str = ""
    date: str = ""  # ISO format, YYYY-MM-DD
    currency: str = "MDL"
    supplier: Party = field(default_factory=Party)
    buyer: Party = field(default_factory=Party)
    lines: list[Line] = field(default_factory=list)
    subtotal: Decimal | None = None
    vat: Decimal | None = None
    total: Decimal | None = None
    source: str = "rules"  # "rules" or "ai"
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(issue.level == "error" for issue in self.issues)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["ok"] = self.ok
        return _plain(data)


def _plain(value):
    """Convert Decimals to strings so the result is JSON-safe without losing precision."""
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value
