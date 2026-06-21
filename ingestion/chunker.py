"""
Section-aware chunker for PDF annual reports.

Strategy:
  1. Detect section headings via regex matching lines like "1. EXECUTIVE SUMMARY"
  2. Split the document into (section_name, body) pairs
  3. Sub-chunk any body that exceeds max_chars at word boundaries with overlap
  4. Each output chunk carries (company, year, section_name) for ChromaDB metadata
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

# Matches the exact heading format produced by our PDF generator and confirmed
# in the extracted text: a newline, then "N. ALL CAPS TEXT", then a newline.
HEADING_RE = re.compile(r'\n(\d+\.\s+[A-Z][A-Z ]+)\n')

MAX_CHARS_DEFAULT = 1_000
OVERLAP           = 100


def _safe_id(text: str) -> str:
    """Replace non-alphanumeric characters with underscores for ChromaDB IDs."""
    return re.sub(r'[^A-Za-z0-9]', '_', text)


def _make_chunk_id(company: str, year: int, section: str, idx: int) -> str:
    return f"{_safe_id(company)}_{year}_{_safe_id(section)}_{idx}"


def _split_into_chunks(text: str, max_chars: int, overlap: int) -> list[str]:
    """
    Split text into chunks of at most max_chars characters, breaking at word
    boundaries and overlapping by `overlap` characters so context isn't lost.
    """
    if len(text) <= max_chars:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            boundary = text.rfind(' ', start, end)
            if boundary > start:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break           # reached end — stop before the overlap loop goes infinite
        start = end - overlap

    return chunks


def chunk_document(
    text: str,
    company: str,
    year: int,
    max_chars: int = MAX_CHARS_DEFAULT,
) -> list[dict]:
    """
    Split a raw PDF text into section-aware chunks.

    Returns a list of chunk dicts:
        {
            "id"          : str,   # unique ChromaDB-safe ID
            "company"     : str,
            "year"        : int,
            "section_name": str,   # e.g. "MANAGEMENT DISCUSSION AND ANALYSIS"
            "text"        : str,
            "char_count"  : int,
        }
    """
    # re.split with a capturing group includes the matched groups in the list:
    # [preamble, heading1, body1, heading2, body2, ...]
    parts = HEADING_RE.split(text)

    chunks: list[dict] = []

    # Preamble = cover page (company name, year, disclaimer)
    preamble = parts[0].strip()
    if preamble:
        for i, sub in enumerate(_split_into_chunks(preamble, max_chars, OVERLAP)):
            chunks.append({
                "id":           _make_chunk_id(company, year, "COVER", i),
                "company":      company,
                "year":         year,
                "section_name": "COVER",
                "text":         sub,
                "char_count":   len(sub),
            })

    # Process section pairs: parts[1], parts[2] = heading, body; parts[3], parts[4]; ...
    for pair_start in range(1, len(parts) - 1, 2):
        raw_heading  = parts[pair_start].strip()
        body         = parts[pair_start + 1].strip() if pair_start + 1 < len(parts) else ""
        # Strip the leading "N. " numbering to get a clean section name
        section_name = re.sub(r'^\d+\.\s+', '', raw_heading).strip()
        if not body:
            continue
        for i, sub in enumerate(_split_into_chunks(body, max_chars, OVERLAP)):
            chunks.append({
                "id":           _make_chunk_id(company, year, section_name, i),
                "company":      company,
                "year":         year,
                "section_name": section_name,
                "text":         sub,
                "char_count":   len(sub),
            })

    return chunks


def chunk_all_from_db(
    db_path: str | Path,
    max_chars: int = MAX_CHARS_DEFAULT,
) -> list[dict]:
    """
    Read every row from the pdf_documents SQLite table and chunk each one.
    Returns a flat list of all chunk dicts across all documents.
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT company, year, raw_text FROM pdf_documents ORDER BY company, year"
    ).fetchall()
    conn.close()

    all_chunks: list[dict] = []
    for row in rows:
        doc_chunks = chunk_document(row["raw_text"], row["company"], row["year"], max_chars)
        all_chunks.extend(doc_chunks)
        print(f"  {row['company']} {row['year']} -> {len(doc_chunks)} chunks")

    return all_chunks
