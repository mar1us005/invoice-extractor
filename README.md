# Invoice Extractor: invoice data, extracted and checked automatically

**English** · [Română](README.ro.md)

Upload PDF or text invoices and get the supplier, buyer, tax codes, products and totals, plus an arithmetic check: do the
lines add up, does the VAT match, is the total correct. Download the result as Excel or JSON.

Extraction works in two ways:

- **With rules,** offline, for invoices in the usual Moldovan and Romanian format.
- **With AI (Claude),** when the `ANTHROPIC_API_KEY` key is set. It also handles invoices in other formats.

The AI result goes through the same checks as the rules result, so a model mistake in the figures doesn't slip into the
table unnoticed.

**Stack:** Python 3.11+ · FastAPI · pypdf · httpx · openpyxl · pytest · GitHub Actions

## What it checks

The messages in the application are in Romanian. Translated:

| Check | Example message |
|---|---|
| quantity × price = amount, on each line | "Line 2: 5 × 350.00 = 1750.00, not 1800.00" |
| sum of lines = total without VAT | "The sum of the lines is 7205.00, but the total without VAT is 7255.00" |
| total without VAT + VAT = total to pay | "7205.00 + VAT 1441.00 ≠ total 8700.00" |
| VAT rate applied correctly | a warning if the VAT doesn't match the rate |
| the tax code has 7 or 13 digits | "The supplier's tax code (12345) doesn't have 7 or 13 digits" |
| the date exists and is not in the future | a warning |

## Running it

```bash
python -m venv .venv && source .venv/bin/activate   # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn invoice_extractor.app:app --reload
```

Open http://127.0.0.1:8000, drag an invoice onto the page (for example `samples/factura-exemplu.txt`) and press
**Extrage** (Extract). The API documentation is at http://127.0.0.1:8000/docs.

For AI mode:

```bash
export ANTHROPIC_API_KEY=...        # on Windows: set ANTHROPIC_API_KEY=...
```

### From the command line

```bash
invoice-extract samples/factura-exemplu.txt                # JSON on the screen
invoice-extract invoices/*.pdf --xlsx result.xlsx          # Excel with an invoices sheet and a lines sheet
```

The command exits with code 1 if any invoice has errors, so it can be used in scripts.

### API

```bash
curl -F "files=@samples/factura-exemplu.txt" -F mode=rules http://127.0.0.1:8000/api/extract
```

`mode` can be `auto` (AI if there is a key, otherwise rules), `rules` or `ai`.

## Running it with Docker

```bash
docker compose up --build
```

The application starts on http://localhost:8000. The image runs as a non-administrator user and has a health check. For AI
mode, set `ANTHROPIC_API_KEY` in the environment before starting; without a key, extraction uses only the rules.

## Structure

```text
src/invoice_extractor/
  text.py       reads text from PDF or text files
  rules.py      extraction with rules (number, date, parties, lines, totals)
  ai.py         extraction with Claude, through the API, with a JSON answer
  validate.py   arithmetic and format checks, shared by both methods
  export.py     JSON and Excel
  app.py        the web application (FastAPI) and the upload page
  cli.py        the command line
tests/          25 tests: rules, real PDF, simulated AI, API, Excel, CLI
```

## Tests

```bash
pytest -q
ruff check src tests
```

The tests generate a real PDF from the sample invoice and simulate the AI answers, so they run without internet and
without a key.

## Limits

- Scanned PDFs (without text) are refused with a clear message; they need OCR first.
- The rules cover the usual tax invoice format; for other formats AI mode is a better fit.

---

Author: **Marius Dicusara** · License: [MIT](LICENSE)
