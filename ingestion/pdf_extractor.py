"""Extracts raw text from PDF annual reports using pypdf."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


def _parse_stem(stem: str) -> tuple[str, int]:
    """
    Derive company name and year from PDF filename stem.
    Expected pattern: {Company_Name}_{YYYY}_annual_report
    e.g. NovaTech_Solutions_2022_annual_report -> ("NovaTech Solutions", 2022)
    """
    parts = stem.split("_")
    year_idx = next(
        (i for i, p in enumerate(parts) if p.isdigit() and len(p) == 4),
        None,
    )
    if year_idx is None:
        raise ValueError(f"Cannot parse year from PDF stem: {stem!r}")
    return " ".join(parts[:year_idx]), int(parts[year_idx])


def extract_pdf(pdf_path: str | Path) -> dict:
    """
    Extract full text from a PDF annual report.

    Returns
    -------
    {
        "company"  : str,
        "year"     : int,
        "file_name": str,
        "text"     : str,   # pages joined with double-newline
    }
    """
    path = Path(pdf_path)
    company, year = _parse_stem(path.stem)

    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        raw = page.extract_text()
        if raw and raw.strip():
            pages.append(raw.strip())

    return {
        "company": company,
        "year": year,
        "file_name": path.name,
        "text": "\n\n".join(pages),
    }
