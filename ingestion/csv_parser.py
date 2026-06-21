"""Parses financial statement CSVs into structured (company, year, line_item, value) records."""

from __future__ import annotations

import csv
from pathlib import Path


def _parse_stem(stem: str) -> tuple[str, int, str]:
    """
    Derive company, year, and statement type from CSV filename stem.
    Expected pattern: {Company_Name}_{YYYY}_{statement_type}
    e.g. Meridian_Corp_2023_income_statement -> ("Meridian Corp", 2023, "income_statement")
    """
    parts = stem.split("_")
    year_idx = next(
        (i for i, p in enumerate(parts) if p.isdigit() and len(p) == 4),
        None,
    )
    if year_idx is None:
        raise ValueError(f"Cannot parse year from CSV stem: {stem!r}")
    company = " ".join(parts[:year_idx])
    year = int(parts[year_idx])
    stmt_type = "_".join(parts[year_idx + 1 :])
    return company, year, stmt_type


def parse_csv(csv_path: str | Path) -> dict:
    """
    Parse a financial statement CSV.

    Returns
    -------
    {
        "company"       : str,
        "year"          : int,
        "statement_type": str,                    # "income_statement" | "balance_sheet"
        "file_name"     : str,
        "rows"          : list[tuple[str, float]] # (line_item, value_crores_inr)
    }
    """
    path = Path(csv_path)
    company, year, stmt_type = _parse_stem(path.stem)

    rows: list[tuple[str, float]] = []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for record in reader:
            line_item = record["line_item"].strip()
            value = float(record["value_crores_inr"])
            rows.append((line_item, value))

    if not rows:
        raise ValueError(f"No data rows found in {path.name}")

    return {
        "company": company,
        "year": year,
        "statement_type": stmt_type,
        "file_name": path.name,
        "rows": rows,
    }
