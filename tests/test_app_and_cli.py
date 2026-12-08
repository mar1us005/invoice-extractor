import json
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from invoice_extractor.app import app
from invoice_extractor.cli import main

client = TestClient(app)


def test_page_and_status():
    assert "Extractor de facturi" in client.get("/").text
    assert client.get("/api/status").json() == {"ai_available": False, "modes": ["auto", "rules", "ai"]}


def test_extract_several_files(sample_pdf, sample_text):
    files = [("files", ("a.pdf", sample_pdf, "application/pdf")),
             ("files", ("b.txt", sample_text.replace("8.646,00", "1,00").encode(), "text/plain"))]
    result = client.post("/api/extract", files=files, data={"mode": "rules"}).json()
    assert [(item["file"], item["ok"], item["total"]) for item in result] == [("a.pdf", True, "8646.00"), ("b.txt", False, "1.00")]


def test_excel_export(sample_pdf):
    response = client.post("/api/extract.xlsx", files=[("files", ("a.pdf", sample_pdf, "application/pdf"))])
    assert response.status_code == 200
    book = load_workbook(BytesIO(response.content))
    assert book["Facturi"]["A2"].value == "AAA 0001234" and book["Facturi"]["J2"].value == "OK"
    assert book["Rânduri"].max_row == 4


def test_bad_input_gives_clear_errors():
    unreadable = client.post("/api/extract", files=[("files", ("x.bin", b"\xff\xfe\x00", "application/octet-stream"))])
    assert unreadable.status_code == 422 and "UTF-8" in unreadable.json()["detail"]
    bad_mode = client.post("/api/extract", files=[("files", ("x.txt", b"Total de plata: 1,00", "text/plain"))],
                           data={"mode": "magic"})
    assert bad_mode.status_code == 400
    big = client.post("/api/extract", files=[("files", ("big.txt", b"a" * (10 * 1024 * 1024 + 1), "text/plain"))])
    assert big.status_code == 413


def test_cli_json_and_xlsx(tmp_path, sample_text, capsys):
    source = tmp_path / "factura.txt"
    source.write_text(sample_text, encoding="utf-8")
    assert main([str(source), "--mode", "rules"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["number"] == "AAA 0001234"
    target = tmp_path / "out.xlsx"
    assert main([str(source), "--xlsx", str(target)]) == 0 and target.stat().st_size > 0
    source.write_text(sample_text.replace("8.646,00", "1,00"), encoding="utf-8")
    assert main([str(source)]) == 1
