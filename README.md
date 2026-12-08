# Invoice Extractor: date din facturi, extrase și verificate automat

Încarci facturi PDF sau text și primești furnizorul, cumpărătorul, codurile fiscale, produsele și totalurile, plus o
verificare aritmetică: dacă rândurile se adună, dacă TVA-ul se potrivește și dacă totalul e corect. Rezultatul se
descarcă în Excel sau JSON.

Extragerea merge în două feluri:

- **Cu reguli**, offline, pentru facturile în formatul obișnuit din Moldova și România.
- **Cu AI (Claude)**, când e setată cheia `ANTHROPIC_API_KEY`. Se descurcă și cu facturi în alte formate.

Rezultatul AI trece prin aceleași verificări ca cel din reguli, deci o greșeală a modelului nu ajunge neobservată în tabel.

**Stack:** Python 3.11+ · FastAPI · pypdf · httpx · openpyxl · pytest · GitHub Actions

## Ce verifică

| Verificare | Exemplu de mesaj |
|---|---|
| cantitate × preț = valoare, pe fiecare rând | „Rândul 2: 5 × 350,00 = 1750,00, nu 1800,00” |
| suma rândurilor = total fără TVA | „Suma rândurilor este 7205,00, dar totalul fără TVA este 7255,00” |
| total fără TVA + TVA = total de plată | „7205,00 + TVA 1441,00 ≠ total 8700,00” |
| cota de TVA aplicată corect | avertisment dacă TVA-ul nu corespunde cotei |
| codul fiscal are 7 sau 13 cifre | „Codul fiscal al furnizorului (12345) nu are 7 sau 13 cifre” |
| data există și nu e în viitor | avertisment |

## Pornire

```bash
python -m venv .venv && source .venv/bin/activate   # pe Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn invoice_extractor.app:app --reload
```

Deschide http://127.0.0.1:8000, trage o factură în pagină (de exemplu `samples/factura-exemplu.txt`) și apasă
**Extrage**. Documentația API se găsește la http://127.0.0.1:8000/docs.

Pentru modul AI:

```bash
export ANTHROPIC_API_KEY=...        # pe Windows: set ANTHROPIC_API_KEY=...
```

### Din linia de comandă

```bash
invoice-extract samples/factura-exemplu.txt                # JSON pe ecran
invoice-extract facturi/*.pdf --xlsx rezultat.xlsx         # Excel cu foile „Facturi” și „Rânduri”
```

Comanda iese cu codul 1 dacă vreo factură are erori, așa că se poate folosi în scripturi.

### API

```bash
curl -F "files=@samples/factura-exemplu.txt" -F mode=rules http://127.0.0.1:8000/api/extract
```

`mode` poate fi `auto` (AI dacă există cheie, altfel reguli), `rules` sau `ai`.

## Pornire cu Docker

```bash
docker compose up --build
```

Aplicația pornește pe http://localhost:8000. Imaginea rulează cu un utilizator fără drepturi de administrator și are verificare de sănătate (healthcheck). Pentru modul AI, pune `ANTHROPIC_API_KEY` în mediu înainte de pornire; fără cheie, extragerea merge doar cu reguli.

## Structura

```text
src/invoice_extractor/
  text.py       citirea textului din PDF sau din fișiere text
  rules.py      extragerea cu reguli (număr, dată, părți, rânduri, totaluri)
  ai.py         extragerea cu Claude, prin API, cu răspuns JSON
  validate.py   verificările aritmetice și de format, comune ambelor metode
  export.py     JSON și Excel
  app.py        aplicația web (FastAPI) și pagina de încărcare
  cli.py        linia de comandă
tests/          25 de teste: reguli, PDF real, AI simulat, API, Excel, CLI
```

## Teste

```bash
pytest -q
ruff check src tests
```

Testele generează un PDF real din factura de exemplu și simulează răspunsurile AI, deci rulează fără internet și fără cheie.

## Limite

- PDF-urile scanate (fără text) sunt refuzate cu un mesaj clar; pentru ele e nevoie de OCR înainte.
- Regulile acoperă formatul obișnuit al facturilor fiscale; pentru alte formate e mai potrivit modul AI.

---

**English:** FastAPI service and CLI that extracts invoice data from PDF/text, either with offline rules or with Claude,
and validates every result with the same arithmetic checks (line totals, subtotal, VAT, grand total, fiscal codes).
Exports to JSON and Excel. 25 tests, CI with GitHub Actions.

Autor: **Dicusară Marius** · Licență: [MIT](LICENSE)
