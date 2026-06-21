"""
Tool 2: Financial Analysis Tool

Queries SQLite and computes key financial ratios for a company + year.

Ratios computed:
  - Net Profit Margin, Gross Profit Margin, EBITDA Margin
  - Return on Equity (ROE), Return on Assets (ROA)
  - Debt-to-Equity Ratio, Current Ratio
  - Revenue Growth YoY (if prior-year data exists)
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

DEFAULT_DB = PROJECT_ROOT / "data" / "financial.db"


# ── SQLite helpers ────────────────────────────────────────────────────────────

def _get_val(conn: sqlite3.Connection, company: str, year: int, line_item: str) -> float | None:
    row = conn.execute(
        "SELECT value FROM financials WHERE company=? AND year=? AND line_item=?",
        (company, year, line_item),
    ).fetchone()
    return float(row[0]) if row else None


def _div(num: float | None, den: float | None) -> float | None:
    if num is None or den is None or den == 0:
        return None
    return num / den


# ── Format helpers ────────────────────────────────────────────────────────────

def _fmt_cr(v: float | None) -> str:
    return f"Rs {v:,.0f} Cr" if v is not None else "N/A"


def _fmt_pct(v: float | None) -> str:
    return f"{v * 100:.1f}%" if v is not None else "N/A"


def _fmt_ratio(v: float | None) -> str:
    return f"{v:.2f}" if v is not None else "N/A"


def _fmt_growth(v: float | None) -> str:
    if v is None:
        return "N/A (no prior-year data)"
    sign = "+" if v >= 0 else ""
    return f"{sign}{v * 100:.1f}%"


# ── Public API ────────────────────────────────────────────────────────────────

def analyze_company(
    company: str,
    year: int,
    db_path: str | Path = DEFAULT_DB,
) -> dict:
    """
    Compute financial ratios for one company + year.

    Returns
    -------
    {
        "company"           : str,
        "year"              : int,
        "metrics"           : dict,   # raw values and computed ratios
        "formatted_analysis": str,    # human-readable block for LLM injection
        "error"             : str | None,
    }
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    # Guard: check data exists
    n = conn.execute(
        "SELECT COUNT(*) FROM financials WHERE company=? AND year=?",
        (company, year),
    ).fetchone()[0]
    if n == 0:
        conn.close()
        msg = f"No financial data found for '{company}' FY{year}."
        return {"company": company, "year": year, "metrics": {},
                "formatted_analysis": msg, "error": msg}

    # Income statement
    revenue      = _get_val(conn, company, year, "Revenue")
    gross_profit = _get_val(conn, company, year, "Gross Profit")
    ebitda       = _get_val(conn, company, year, "EBITDA")
    ebit         = _get_val(conn, company, year, "EBIT")
    net_profit   = _get_val(conn, company, year, "Net Profit")
    interest_exp = _get_val(conn, company, year, "Interest Expense")

    # Balance sheet
    total_assets   = _get_val(conn, company, year, "Total Assets")
    current_assets = _get_val(conn, company, year, "Current Assets")
    current_liab   = _get_val(conn, company, year, "Current Liabilities")
    total_liab     = _get_val(conn, company, year, "Total Liabilities")
    equity         = _get_val(conn, company, year, "Shareholders Equity")
    lt_debt        = _get_val(conn, company, year, "Long-term Debt")
    st_debt        = _get_val(conn, company, year, "Short-term Debt")

    # Prior-year revenue for growth rate
    prior_rev = _get_val(conn, company, year - 1, "Revenue")
    prior_np  = _get_val(conn, company, year - 1, "Net Profit")
    conn.close()

    # Computed ratios
    total_debt        = (lt_debt or 0.0) + (st_debt or 0.0)
    net_profit_margin = _div(net_profit,    revenue)
    gross_margin      = _div(gross_profit,  revenue)
    ebitda_margin     = _div(ebitda,        revenue)
    roe               = _div(net_profit,    equity)
    roa               = _div(net_profit,    total_assets)
    debt_to_equity    = _div(total_liab,    equity)
    current_ratio     = _div(current_assets, current_liab)
    revenue_growth    = _div(revenue - prior_rev, prior_rev) if prior_rev else None
    np_growth         = _div(net_profit - prior_np, prior_np) if prior_np else None

    metrics = {
        # Absolute values (Rs Crores)
        "revenue":               revenue,
        "gross_profit":          gross_profit,
        "ebitda":                ebitda,
        "net_profit":            net_profit,
        "total_assets":          total_assets,
        "current_assets":        current_assets,
        "current_liabilities":   current_liab,
        "total_liabilities":     total_liab,
        "shareholders_equity":   equity,
        "total_debt":            total_debt,
        # Ratios (decimals — multiply by 100 for %)
        "net_profit_margin":     net_profit_margin,
        "gross_profit_margin":   gross_margin,
        "ebitda_margin":         ebitda_margin,
        "roe":                   roe,
        "roa":                   roa,
        "debt_to_equity":        debt_to_equity,
        "current_ratio":         current_ratio,
        "revenue_growth":        revenue_growth,
        "net_profit_growth":     np_growth,
    }

    lines = [
        f"FINANCIAL ANALYSIS: {company} (FY{year})",
        "=" * 52,
        f"  Revenue                  : {_fmt_cr(revenue)}",
        f"  Revenue Growth (YoY)     : {_fmt_growth(revenue_growth)}",
        f"  Gross Profit             : {_fmt_cr(gross_profit)}",
        f"  EBITDA                   : {_fmt_cr(ebitda)}",
        f"  Net Profit               : {_fmt_cr(net_profit)}",
        f"  Net Profit Growth (YoY)  : {_fmt_growth(np_growth)}",
        "",
        "  Profitability Ratios:",
        f"    Net Profit Margin      : {_fmt_pct(net_profit_margin)}",
        f"    Gross Profit Margin    : {_fmt_pct(gross_margin)}",
        f"    EBITDA Margin          : {_fmt_pct(ebitda_margin)}",
        "",
        "  Return Ratios:",
        f"    Return on Equity (ROE) : {_fmt_pct(roe)}",
        f"    Return on Assets (ROA) : {_fmt_pct(roa)}",
        "",
        "  Leverage & Liquidity:",
        f"    Debt-to-Equity         : {_fmt_ratio(debt_to_equity)}",
        f"    Current Ratio          : {_fmt_ratio(current_ratio)}",
        f"    Total Debt             : {_fmt_cr(total_debt)}",
        "",
        "  Balance Sheet Summary:",
        f"    Total Assets           : {_fmt_cr(total_assets)}",
        f"    Shareholders Equity    : {_fmt_cr(equity)}",
        f"    Total Liabilities      : {_fmt_cr(total_liab)}",
        f"    Current Assets         : {_fmt_cr(current_assets)}",
        f"    Current Liabilities    : {_fmt_cr(current_liab)}",
    ]

    return {
        "company": company,
        "year": year,
        "metrics": metrics,
        "formatted_analysis": "\n".join(lines),
        "error": None,
    }
