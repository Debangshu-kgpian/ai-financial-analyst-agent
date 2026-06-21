"""
Ingestion orchestrator — ties pdf_extractor, csv_parser, and db_writer together.

Public API (called by FastAPI endpoints in Phase 5):
    ingest_pdf_file(pdf_path, db_path) -> dict
    ingest_csv_file(csv_path, db_path) -> dict

Standalone test (Phase 1 verification):
    python -m ingestion.ingest
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.csv_parser import parse_csv
from ingestion.db_writer import (
    get_connection,
    init_db,
    list_companies,
    log_ingestion,
    write_financials,
    write_pdf_document,
)
from ingestion.pdf_extractor import extract_pdf

DEFAULT_DB = PROJECT_ROOT / "data" / "financial.db"


# ── Public ingestion functions ────────────────────────────────────────────────

def ingest_pdf_file(pdf_path: str | Path, db_path: str | Path = DEFAULT_DB) -> dict:
    """
    Extract text from one PDF and persist it to SQLite (pdf_documents table).
    Returns the extracted metadata dict.
    """
    pdf_path = Path(pdf_path)
    data = extract_pdf(pdf_path)
    with get_connection(db_path) as conn:
        write_pdf_document(
            conn,
            company=data["company"],
            year=data["year"],
            file_name=data["file_name"],
            raw_text=data["text"],
        )
        log_ingestion(conn, data["file_name"], "pdf", data["company"], data["year"])
    return data


def ingest_csv_file(csv_path: str | Path, db_path: str | Path = DEFAULT_DB) -> dict:
    """
    Parse one financial CSV and persist rows to SQLite (financials table).
    Returns the parsed metadata dict (with 'rows_written' appended).
    """
    csv_path = Path(csv_path)
    data = parse_csv(csv_path)
    with get_connection(db_path) as conn:
        n = write_financials(
            conn,
            company=data["company"],
            year=data["year"],
            statement_type=data["statement_type"],
            rows=data["rows"],
        )
        log_ingestion(conn, data["file_name"], "csv", data["company"], data["year"])
    data["rows_written"] = n
    return data


def ingest_directory(
    pdf_dir: Path | None = None,
    csv_dir: Path | None = None,
    db_path: Path = DEFAULT_DB,
) -> dict:
    """
    Ingest all PDFs and CSVs from the given directories.
    Returns a summary dict with keys 'pdfs', 'csvs', 'errors'.
    """
    init_db(db_path)
    results: dict = {"pdfs": [], "csvs": [], "errors": []}

    if pdf_dir and pdf_dir.exists():
        for f in sorted(pdf_dir.glob("*.pdf")):
            try:
                meta = ingest_pdf_file(f, db_path)
                results["pdfs"].append(meta)
                print(f"  [PDF] {f.name:<55} {meta['company']} {meta['year']}  ({len(meta['text']):,} chars)")
            except Exception as exc:
                results["errors"].append({"file": str(f), "error": str(exc)})
                print(f"  [ERR] {f.name}: {exc}")

    if csv_dir and csv_dir.exists():
        for f in sorted(csv_dir.glob("*.csv")):
            try:
                meta = ingest_csv_file(f, db_path)
                results["csvs"].append(meta)
                print(f"  [CSV] {f.name:<55} {meta['company']} {meta['year']}  {meta['statement_type']}  ({meta['rows_written']} rows)")
            except Exception as exc:
                results["errors"].append({"file": str(f), "error": str(exc)})
                print(f"  [ERR] {f.name}: {exc}")

    return results


# ── Verification queries (Phase 1 test output) ────────────────────────────────

def _print_verification(db_path: Path) -> None:
    with get_connection(db_path) as conn:
        print("\n-- financials table -------------------------------------------------")
        rows = conn.execute(
            """
            SELECT company, year, statement_type, COUNT(*) AS n
            FROM   financials
            GROUP  BY company, year, statement_type
            ORDER  BY company, year, statement_type
            """
        ).fetchall()
        for r in rows:
            print(f"  {r['company']:<25} {r['year']}  {r['statement_type']:<20}  {r['n']} line items")

        print("\n-- pdf_documents table ----------------------------------------------")
        rows = conn.execute(
            "SELECT company, year, LENGTH(raw_text) AS chars FROM pdf_documents ORDER BY company, year"
        ).fetchall()
        for r in rows:
            print(f"  {r['company']:<25} {r['year']}  {r['chars']:,} chars extracted")

        print("\n-- ingestion_log summary --------------------------------------------")
        rows = conn.execute(
            "SELECT file_type, status, COUNT(*) AS n FROM ingestion_log GROUP BY file_type, status"
        ).fetchall()
        for r in rows:
            print(f"  {r['file_type']:<5}  {r['n']} files  status={r['status']}")

        print("\n-- sample query: Net Profit by company + year -----------------------")
        rows = conn.execute(
            """
            SELECT company, year, value
            FROM   financials
            WHERE  line_item = 'Net Profit'
            ORDER  BY company, year
            """
        ).fetchall()
        for r in rows:
            print(f"  {r['company']:<25} {r['year']}   Net Profit = Rs {r['value']:>8,.0f} Cr")

        print("\n-- balance sheet integrity check (Assets = Liabilities + Equity) ---")
        for company in list_companies(conn):
            for year in [2022, 2023]:
                def get_val(item: str) -> float:
                    row = conn.execute(
                        "SELECT value FROM financials WHERE company=? AND year=? AND line_item=?",
                        (company, year, item),
                    ).fetchone()
                    return row["value"] if row else 0.0

                assets = get_val("Total Assets")
                liab   = get_val("Total Liabilities")
                equity = get_val("Shareholders Equity")
                diff   = abs(assets - (liab + equity))
                status = "OK" if diff < 1 else f"MISMATCH (diff={diff})"
                print(f"  {company:<25} {year}  {assets:,.0f} = {liab:,.0f} + {equity:,.0f}  [{status}]")


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    pdf_dir = PROJECT_ROOT / "synthetic" / "sample_pdfs"
    csv_dir = PROJECT_ROOT / "synthetic" / "sample_csvs"
    db_path = DEFAULT_DB

    print(f"Database : {db_path}")
    print(f"PDF dir  : {pdf_dir}")
    print(f"CSV dir  : {csv_dir}\n")

    results = ingest_directory(pdf_dir=pdf_dir, csv_dir=csv_dir, db_path=db_path)

    n_pdf = len(results["pdfs"])
    n_csv = len(results["csvs"])
    n_err = len(results["errors"])
    print(f"\nIngested: {n_pdf} PDFs, {n_csv} CSVs, {n_err} errors")

    if results["errors"]:
        for e in results["errors"]:
            print(f"  ERROR: {e['file']} — {e['error']}")

    _print_verification(db_path)


if __name__ == "__main__":
    main()
