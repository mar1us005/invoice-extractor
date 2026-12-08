"""Export of extracted invoices to JSON and Excel."""
from __future__ import annotations

import json
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from .models import Invoice


def to_json(invoices: list[Invoice]) -> str:
    return json.dumps([invoice.to_dict() for invoice in invoices], ensure_ascii=False, indent=2)


def to_xlsx(invoices: list[Invoice]) -> bytes:
    """Two sheets: one row per invoice, and one row per product line."""
    book = Workbook()
    summary = book.active
    summary.title = "Facturi"
    summary.append(["Număr", "Data", "Furnizor", "Cod fiscal furnizor", "Cumpărător", "Fără TVA", "TVA", "Total",
                    "Valută", "Verificare", "Probleme"])
    details = book.create_sheet("Rânduri")
    details.append(["Număr factură", "Produs", "U.M.", "Cantitate", "Preț", "TVA %", "Valoare"])
    for invoice in invoices:
        summary.append([
            invoice.number, invoice.date, invoice.supplier.name, invoice.supplier.fiscal_code, invoice.buyer.name,
            _num(invoice.subtotal), _num(invoice.vat), _num(invoice.total), invoice.currency,
            "OK" if invoice.ok else "DE VERIFICAT", "; ".join(issue.message for issue in invoice.issues),
        ])
        for line in invoice.lines:
            details.append([invoice.number, line.description, line.unit, _num(line.quantity), _num(line.unit_price),
                            _num(line.vat_rate), _num(line.amount)])
    for sheet in (summary, details):
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        for column in sheet.columns:
            width = max(len(str(cell.value or "")) for cell in column)
            sheet.column_dimensions[column[0].column_letter].width = min(max(width + 2, 10), 60)
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _num(value):
    return None if value is None else float(value)
