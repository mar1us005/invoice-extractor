from decimal import Decimal

import pytest

from invoice_extractor import extract_file, extract_text
from invoice_extractor.numbers import parse_amount
from invoice_extractor.text import UnreadableDocument


@pytest.mark.parametrize("text, expected", [
    ("1.234,56", "1234.56"), ("1,234.56", "1234.56"), ("1 234,5", "1234.5"), ("2500", "2500"),
    ("45,50", "45.50"), ("1.000.000", "1000000"), ("", None), ("abc", None),
])
def test_amounts_in_both_formats(text, expected):
    value = parse_amount(text)
    assert (None if value is None else str(value)) == expected


def test_sample_text_is_fully_extracted(sample_text):
    invoice = extract_text(sample_text, "rules")
    assert invoice.number == "AAA 0001234"
    assert invoice.date == "2026-12-05"
    assert (invoice.supplier.name, invoice.supplier.fiscal_code) == ("Alfa Tehnic SRL", "1000000000011")
    assert (invoice.buyer.name, invoice.buyer.fiscal_code) == ("Beta Comert SRL", "1000000000022")
    assert [line.description for line in invoice.lines] == ["Monitor 24 inch IPS", "Tastatura wireless", "Cablu HDMI 2 m"]
    first = invoice.lines[0]
    assert (first.unit, first.quantity, first.unit_price, first.amount, first.vat_rate) == (
        "buc", Decimal("2"), Decimal("2500.00"), Decimal("5000.00"), Decimal("20"))
    assert (invoice.subtotal, invoice.vat, invoice.total) == (Decimal("7205.00"), Decimal("1441.00"), Decimal("8646.00"))
    assert invoice.ok and invoice.issues == []


def test_pdf_gives_the_same_result_as_text(sample_text, sample_pdf):
    from_pdf, from_text = extract_file(sample_pdf, "factura.pdf", "rules"), extract_text(sample_text, "rules")
    assert from_pdf.to_dict() == from_text.to_dict()


def test_wrong_line_amount_is_reported(sample_text):
    invoice = extract_text(sample_text.replace("| 1.750,00", "| 1.800,00"), "rules")
    codes = {issue.code for issue in invoice.issues}
    assert not invoice.ok
    assert {"line_amount", "subtotal_mismatch"} <= codes


def test_wrong_total_is_reported(sample_text):
    invoice = extract_text(sample_text.replace("8.646,00", "8.700,00"), "rules")
    assert [issue.code for issue in invoice.issues] == ["total_mismatch"]


def test_bad_fiscal_code_and_missing_lines():
    invoice = extract_text("Factura nr. 15\nFurnizor: X SRL\nCod fiscal: 12345\nTotal de plata: 100,00", "rules")
    codes = {issue.code for issue in invoice.issues}
    assert {"fiscal_code_format", "no_lines", "date_missing"} <= codes


def test_impossible_date_is_ignored():
    invoice = extract_text("Factura nr. 15 din 31.02.2026\n1 Serviciu 1 10,00 10,00\nTotal de plata: 10,00", "rules")
    assert invoice.date == ""


def test_scanned_pdf_without_text_is_rejected():
    from io import BytesIO

    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    page = canvas.Canvas(buffer)
    page.rect(10, 10, 100, 100)
    page.save()
    with pytest.raises(UnreadableDocument, match="scanat"):
        extract_file(buffer.getvalue(), "scan.pdf", "rules")


def test_unknown_mode_is_refused(sample_text):
    with pytest.raises(ValueError, match="Mod necunoscut"):
        extract_text(sample_text, "magic")
