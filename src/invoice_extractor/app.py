"""Web app: upload one or more invoices, see the extracted data and the checks, download Excel."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from . import ai
from .export import to_xlsx
from .service import MODES, extract_file
from .text import UnreadableDocument

MAX_FILE_BYTES = 10 * 1024 * 1024
STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Invoice Extractor", version="1.0.0")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/status")
def status() -> dict:
    return {"ai_available": ai.available(), "modes": list(MODES)}


async def _extract(files: list[UploadFile], mode: str):
    if not files:
        raise HTTPException(400, "Alege cel puțin un fișier.")
    results = []
    for upload in files:
        content = await upload.read(MAX_FILE_BYTES + 1)
        if len(content) > MAX_FILE_BYTES:
            raise HTTPException(413, f"{upload.filename}: fișierul depășește 10 MB.")
        try:
            results.append((upload.filename, extract_file(content, upload.filename or "", mode)))
        except UnreadableDocument as error:
            raise HTTPException(422, f"{upload.filename}: {error}") from error
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        except ai.AIError as error:
            raise HTTPException(502, str(error)) from error
    return results


@app.post("/api/extract")
async def extract(files: list[UploadFile] = File(...), mode: str = Form("auto")) -> list[dict]:
    return [{"file": name, **invoice.to_dict()} for name, invoice in await _extract(files, mode)]


@app.post("/api/extract.xlsx")
async def extract_xlsx(files: list[UploadFile] = File(...), mode: str = Form("auto")) -> Response:
    invoices = [invoice for _, invoice in await _extract(files, mode)]
    return Response(
        to_xlsx(invoices),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="facturi.xlsx"'},
    )
