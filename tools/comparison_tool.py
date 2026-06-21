"""
Tool 3: Company Comparison Tool

Side-by-side comparison of 2+ companies for a given year, covering
revenue growth, profitability, leverage, and efficiency ratios.
Produces a formatted table and a machine-readable verdict block.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

DEFAULT_DB = PROJECT_ROOT / "data" / "financial.db"


# ── Shared helpers (mirrors financial_analysis_tool to keep tools independent) ─

def _get_val(conn: sqlite3.Connection, company: str, year: int, item: str) -> float | None:
    row = conn.execute(
        "SELECT value FROM financials WHERE company=? AND year=? AND line_item=?",
        (company, year, item),
    ).fetchone()
    return float(row[0]) if row else None


def _div(n: float | None, d: float | None) -> float | None:
    if n is None or d is None or d == 0:
        return None
    return n / d


def _fetch_metrics(conn: sqlite3.Connection, company: str, year: int) -> dict:
    """Pull raw values and compute ratios for one company-year."""
    revenue        = _get_val(conn, company, year, "Revenue")
    gross_profit   = _get_val(conn, company, year, "Gross Profit")
    ebitda         = _get_val(conn, company, year, "EBITDA")
    net_profit     = _get_val(conn, company, year, "Net Profit")
    total_assets   = _get_val(conn, company, year, "Total Assets")
    current_assets = _get_val(conn, company, year, "Current Assets")
    current_liab   = _get_val(conn, company, year, "Current Liabilities")
    total_liab     = _get_val(conn, company, year, "Total Liabilities")
    equity         = _get_val(conn, company, year, "Shareholders Equity")
    lt_debt        = _get_val(conn, company, year, "Long-term Debt")
    st_debt        = _get_val(conn, company, year, "Short-term Debt")
    prior_rev      = _get_val(conn, company, year - 1, "Revenue")
    prior_np       = _get_val(conn, company, year - 1, "Net Profit")

    return {
        "revenue":             revenue,
        "net_profit":          net_profit,
        "total_assets":        total_assets,
        "total_debt":          (lt_debt or 0) + (st_debt or 0),
        "shareholders_equity": equity,
        "net_profit_margin":   _div(net_profit,    revenue),
        "gross_profit_margin": _div(gross_profit,  revenue),
        "ebitda_margin":       _div(ebitda,        revenue),
        "roe":                 _div(net_profit,    equity),
        "roa":                 _div(net_profit,    total_assets),
        "debt_to_equity":      _div(total_liab,    equity),
        "current_ratio":       _div(current_assets, current_liab),
        "revenue_growth":      _div(revenue - prior_rev, prior_rev) if prior_rev else None,
        "net_profit_growth":   _div(net_profit - prior_np, prior_np) if prior_np else None,
    }


# ── Format helpers ─────────────────────────────────────────────────────────────

def _fmt(v: float | None, kind: str) -> str:
    if v is None:
        return "N/A"
    if kind == "cr":
        return f"Rs {v:,.0f} Cr"
    if kind == "pct":
        return f"{v * 100:.1f}%"
    if kind == "ratio":
        return f"{v:.2f}"
    if kind == "growth":
        return f"{'+' if v >= 0 else ''}{v * 100:.1f}%"
    return str(v)


# ── Public API ─────────────────────────────────────────────────────────────────

def compare_companies(
    companies: list[str],
    year: int,
    db_path: str | Path = DEFAULT_DB,
) -> dict:
    """
    Side-by-side financial comparison of 2+ companies for the same fiscal year.

    Parameters
    ----------
    companies : list of company names matching those stored in SQLite.
    year      : fiscal year to compare.

    Returns
    -------
    {
        "year"                : int,
        "companies"           : list[str],
        "data"                : dict[company -> metrics_dict],
        "formatted_comparison": str,    # table + verdict, ready for LLM
        "winners"             : dict,   # metric -> winning company
        "error"               : str | None,
    }
    """
    if len(companies) < 2:
        msg = "compare_companies requires at least 2 companies."
        return {"year": year, "companies": companies, "data": {},
                "formatted_comparison": msg, "winners": {}, "error": msg}

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    data: dict[str, dict] = {}
    missing: list[str] = []

    for company in companies:
        n = conn.execute(
            "SELECT COUNT(*) FROM financials WHERE company=? AND year=?",
            (company, year),
        ).fetchone()[0]
        if n == 0:
            missing.append(company)
        else:
            data[company] = _fetch_metrics(conn, company, year)

    conn.close()

    if not data:
        msg = f"No data found for any company in FY{year}."
        return {"year": year, "companies": companies, "data": {},
                "formatted_comparison": msg, "winners": {}, "error": msg}

    # ── Build comparison table ─────────────────────────────────────────────────
    METRICS: list[tuple[str, str, str]] = [
        ("Revenue",              "revenue",             "cr"),
        ("Revenue Growth (YoY)", "revenue_growth",      "growth"),
        ("Net Profit",           "net_profit",          "cr"),
        ("Net Profit Growth YoY","net_profit_growth",   "growth"),
        ("Net Profit Margin",    "net_profit_margin",   "pct"),
        ("Gross Profit Margin",  "gross_profit_margin", "pct"),
        ("EBITDA Margin",        "ebitda_margin",       "pct"),
        ("ROE",                  "roe",                 "pct"),
        ("ROA",                  "roa",                 "pct"),
        ("Debt-to-Equity",       "debt_to_equity",      "ratio"),
        ("Current Ratio",        "current_ratio",       "ratio"),
        ("Total Assets",         "total_assets",        "cr"),
        ("Total Debt",           "total_debt",          "cr"),
    ]

    label_w = 24
    col_w   = max(max(len(c) for c in companies) + 2, 18)
    divider = "-" * (label_w + col_w * len(companies))

    present = [c for c in companies if c in data]

    hdr_row = f"{'Metric':<{label_w}}" + "".join(f"{c:>{col_w}}" for c in present)
    rows = [
        f"COMPANY COMPARISON — FY{year}",
        "=" * len(hdr_row),
        hdr_row,
        divider,
    ]
    for label, key, kind in METRICS:
        row = f"{label:<{label_w}}"
        for c in present:
            row += f"{_fmt(data[c].get(key), kind):>{col_w}}"
        rows.append(row)

    # ── Verdict block ──────────────────────────────────────────────────────────
    winners: dict[str, str] = {}

    def _winner(key: str, higher_is_better: bool = True) -> tuple[str, float] | None:
        vals = {c: data[c].get(key) for c in present if data[c].get(key) is not None}
        if not vals:
            return None
        w = max(vals, key=vals.__getitem__) if higher_is_better else min(vals, key=vals.__getitem__)
        return w, vals[w]

    rows += ["", "ASSESSMENT:"]

    checks = [
        ("Profitability (Net Margin)",   "net_profit_margin",   "pct",   True),
        ("Returns (ROE)",                "roe",                 "pct",   True),
        ("Returns (ROA)",                "roa",                 "pct",   True),
        ("Lower Leverage (D/E)",         "debt_to_equity",      "ratio", False),
        ("Liquidity (Current Ratio)",    "current_ratio",       "ratio", True),
        ("Revenue Scale",                "revenue",             "cr",    True),
        ("Revenue Growth",               "revenue_growth",      "growth",True),
    ]

    for label, key, kind, higher in checks:
        result = _winner(key, higher)
        if result:
            w, v = result
            winners[label] = w
            rows.append(f"  {label:<30}: {w}  ({_fmt(v, kind)})")

    if missing:
        rows.append(f"\n  Note: no data found for: {', '.join(missing)}")

    return {
        "year": year,
        "companies": companies,
        "data": data,
        "formatted_comparison": "\n".join(rows),
        "winners": winners,
        "error": None,
    }
