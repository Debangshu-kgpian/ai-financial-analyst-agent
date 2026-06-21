"""SQLite persistence layer for structured financial data and raw PDF text."""

from __future__ import annotations

import sqlite3
from pathlib import Path

# ── Schema ────────────────────────────────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS financials (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    company        TEXT    NOT NULL,
    year           INTEGER NOT NULL,
    statement_type TEXT    NOT NULL,
    line_item      TEXT    NOT NULL,
    value          REAL    NOT NULL,
    unit           TEXT    DEFAULT 'Crores INR',
    UNIQUE(company, year, statement_type, line_item)
);

CREATE TABLE IF NOT EXISTS pdf_documents (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company     TEXT    NOT NULL,
    year        INTEGER NOT NULL,
    file_name   TEXT    NOT NULL,
    raw_text    TEXT    NOT NULL,
    ingested_at TEXT    DEFAULT (datetime('now')),
    UNIQUE(company, year)
);

CREATE TABLE IF NOT EXISTS ingestion_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name     TEXT    NOT NULL,
    file_type     TEXT    NOT NULL,
    company       TEXT,
    year          INTEGER,
    status        TEXT    DEFAULT 'success',
    error_message TEXT,
    ingested_at   TEXT    DEFAULT (datetime('now'))
);
"""

# ── Connection ────────────────────────────────────────────────────────────────

def get_connection(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: str | Path) -> None:
    """Create all tables (idempotent — safe to call on every startup)."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.executescript(_SCHEMA)

# ── Writers ───────────────────────────────────────────────────────────────────

def write_financials(
    conn: sqlite3.Connection,
    company: str,
    year: int,
    statement_type: str,
    rows: list[tuple[str, float]],
) -> int:
    """Upsert financial line items. Returns number of rows written."""
    conn.executemany(
        """
        INSERT OR REPLACE INTO financials
            (company, year, statement_type, line_item, value)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(company, year, statement_type, item, val) for item, val in rows],
    )
    return len(rows)


def write_pdf_document(
    conn: sqlite3.Connection,
    company: str,
    year: int,
    file_name: str,
    raw_text: str,
) -> None:
    """Upsert a PDF document's extracted raw text."""
    conn.execute(
        """
        INSERT OR REPLACE INTO pdf_documents (company, year, file_name, raw_text)
        VALUES (?, ?, ?, ?)
        """,
        (company, year, file_name, raw_text),
    )


def log_ingestion(
    conn: sqlite3.Connection,
    file_name: str,
    file_type: str,
    company: str | None,
    year: int | None,
    status: str = "success",
    error_message: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO ingestion_log
            (file_name, file_type, company, year, status, error_message)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (file_name, file_type, company, year, status, error_message),
    )

# ── Readers (used by tools in Phase 3) ───────────────────────────────────────

def query_financials(
    conn: sqlite3.Connection,
    company: str,
    year: int,
    statement_type: str | None = None,
) -> list[sqlite3.Row]:
    """Return all financial rows for a company+year, optionally filtered by statement type."""
    if statement_type:
        return conn.execute(
            "SELECT * FROM financials WHERE company=? AND year=? AND statement_type=? ORDER BY id",
            (company, year, statement_type),
        ).fetchall()
    return conn.execute(
        "SELECT * FROM financials WHERE company=? AND year=? ORDER BY statement_type, id",
        (company, year),
    ).fetchall()


def list_companies(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT DISTINCT company FROM financials ORDER BY company").fetchall()
    return [r["company"] for r in rows]


def list_years(conn: sqlite3.Connection, company: str) -> list[int]:
    rows = conn.execute(
        "SELECT DISTINCT year FROM financials WHERE company=? ORDER BY year",
        (company,),
    ).fetchall()
    return [r["year"] for r in rows]
