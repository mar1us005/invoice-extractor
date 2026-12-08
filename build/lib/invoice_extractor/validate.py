"""Arithmetic and format checks. Every extraction, by rules or by AI, goes through the same checks."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from .models import Invoice, Issue
from .numbers import money

TOLERANCE = Decimal("0.02")


def validate(invoice: Invoice) -> Invoice:
    issues: list[Issue] = []

    def add(level: str, code: str, message: str) -> None:
        issues.append(Issue(level, code, message))

    if not invoice.number:
        add("warning", "number_missing", "Numărul facturii nu a fost găsit.")
    if not invoice.date:
        add("warning", "date_missing", "Data facturii nu a fost găsită.")
    elif date.fromisoformat(invoice.date) > date.today():
        add("warning", "date_future", "Data facturii este în viitor.")
    for role, party in (("furnizorului", invoice.supplier), ("cumpărătorului", invoice.buyer)):
        code = party.fiscal_code
        if code and not (code.isdigit() and len(code) in (7, 13)):
            add("error", "fiscal_code_format", f"Codul fiscal al {role} ({code}) nu are 7 sau 13 cifre.")
    if not invoice.supplier.fiscal_code:
        add("warning", "supplier_code_missing", "Codul fiscal al furnizorului lipsește.")
    if not invoice.lines:
        add("error", "no_lines", "Nu a fost găsit niciun rând de produs.")

    for position, line in enumerate(invoice.lines, start=1):
        expected = money(line.quantity * line.unit_price)
        if abs(expected - line.amount) > TOLERANCE:
            add("error", "line_amount",
                f"Rândul {position} ({line.description}): {line.quantity} × {line.unit_price} = {expected}, "
                f"nu {line.amount}.")

    lines_sum = money(sum((line.amount for line in invoice.lines), Decimal(0)))
    if invoice.subtotal is None and invoice.lines:
        invoice.subtotal = lines_sum
    elif invoice.subtotal is not None and invoice.lines and abs(invoice.subtotal - lines_sum) > TOLERANCE:
        add("error", "subtotal_mismatch", f"Suma rândurilor este {lines_sum}, dar totalul fără TVA este {invoice.subtotal}.")

    if invoice.total is None:
        add("error", "total_missing", "Totalul de plată nu a fost găsit.")
    elif invoice.subtotal is not None:
        vat = invoice.vat if invoice.vat is not None else Decimal(0)
        if abs(invoice.subtotal + vat - invoice.total) > TOLERANCE:
            add("error", "total_mismatch", f"{invoice.subtotal} + TVA {vat} ≠ total {invoice.total}.")

    rates = {line.vat_rate for line in invoice.lines if line.vat_rate is not None}
    if invoice.vat is not None and invoice.subtotal and len(rates) == 1:
        rate = rates.pop()
        expected_vat = money(invoice.subtotal * rate / 100)
        if abs(expected_vat - invoice.vat) > TOLERANCE * max(1, len(invoice.lines)):
            add("warning", "vat_rate", f"TVA de {rate}% din {invoice.subtotal} ar fi {expected_vat}, pe factură e {invoice.vat}.")

    invoice.issues = issues
    return invoice
