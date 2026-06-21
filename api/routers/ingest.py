"""
Ingestion endpoints:
    POST /upload/pdf   — upload a PDF annual report → SQLite + ChromaDB
    POST /upload/csv   — upload a financial CSV     → SQLite
    GET  /status       — list loaded companies, years, and chunk count
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from api.schemas import StatusResponse, UploadCSVResponse, UploadPDFResponse
from ingestion.db_writer import get_connection
from ingestion.embed_pipeline import process_pdf
from ingestion.embedder import get_collection
from ingestion.ingest import ingest_csv_file, ingest_pdf_file

DEFAULT_DB     = PROJECT_ROOT / "data" / "financial.db"
DEFAULT_CHROMA = PROJECT_ROOT / "data" / "chroma_db"

router = APIRouter(prefix="/upload", tags=["ingestion"])


# ── POST /upload/pdf ──────────────────────────────────────────────────────────

@router.post("/pdf", response_model=UploadPDFResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF annual report.  The filename must follow the convention
    `{Company_Name}_{Year}.pdf`, e.g. `Meridian_Corp_2023.pdf`.

    Processing:
      1. Saves file to a temp path preserving the original filename.
      2. Extracts text and writes to SQLite (pdf_documents table).
      3. Chunks text and embeds into ChromaDB.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a .pdf")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Write to a temp file with the ORIGINAL filename — _parse_stem needs it
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / file.filename
        tmp_path.write_bytes(content)

        try:
            meta = ingest_pdf_file(tmp_path, DEFAULT_DB)
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Could not parse PDF filename or extract text: {exc}. "
                       "Filename must be like 'Company_Name_2023.pdf'.",
            )

    # Embed into ChromaDB (runs after temp dir is gone — text is in `meta`)
    try:
        n_chunks = process_pdf(
            company    = meta["company"],
            year       = meta["year"],
            raw_text   = meta["text"],
            chroma_dir = DEFAULT_CHROMA,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Text extracted and stored, but ChromaDB embedding failed: {exc}",
        )

    return UploadPDFResponse(
        status          = "ok",
        company         = meta["company"],
        year            = meta["year"],
        filename        = meta["file_name"],
        chunks_embedded = n_chunks,
    )


# ── POST /upload/csv ──────────────────────────────────────────────────────────

@router.post("/csv", response_model=UploadCSVResponse)
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload a financial statement CSV.  The filename must follow the convention
    `{Company_Name}_{Year}_{statement_type}.csv`,
    e.g. `Meridian_Corp_2023_income_statement.csv`.
    """
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a .csv")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / file.filename
        tmp_path.write_bytes(content)

        try:
            meta = ingest_csv_file(tmp_path, DEFAULT_DB)
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Could not parse CSV: {exc}. "
                       "Filename must be like 'Company_Name_2023_income_statement.csv'.",
            )

    return UploadCSVResponse(
        status         = "ok",
        company        = meta["company"],
        year           = meta["year"],
        statement_type = meta["statement_type"],
        filename       = meta["file_name"],
        rows_written   = meta["rows_written"],
    )


# ── GET /status ───────────────────────────────────────────────────────────────

@router.get("/status", response_model=StatusResponse)
def get_status():
    """Return loaded companies, years, and ChromaDB chunk count."""
    try:
        with get_connection(DEFAULT_DB) as conn:
            companies = [
                r[0] for r in conn.execute(
                    "SELECT DISTINCT company FROM financials ORDER BY company"
                ).fetchall()
            ]
            years = [
                r[0] for r in conn.execute(
                    "SELECT DISTINCT year FROM financials ORDER BY year"
                ).fetchall()
            ]
    except Exception:
        companies, years = [], []

    try:
        total_chunks = get_collection(DEFAULT_CHROMA).count()
    except Exception:
        total_chunks = 0

    return StatusResponse(
        companies    = companies,
        years        = years,
        total_chunks = total_chunks,
    )
