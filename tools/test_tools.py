"""
Phase 3 standalone test: exercises all three tools against synthetic data.

Run:
    python -m tools.test_tools
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.comparison_tool import compare_companies
from tools.financial_analysis_tool import analyze_company
from tools.rag_tool import rag_search


def banner(title: str) -> None:
    bar = "=" * 64
    print(f"\n{bar}")
    print(f"  {title}")
    print(bar)


def section(title: str) -> None:
    print(f"\n-- {title} " + "-" * (60 - len(title)))


# ── Test 1: RAG — unfiltered ──────────────────────────────────────────────────

def test_rag_unfiltered() -> None:
    banner("TEST 1 — RAG Tool: unfiltered query")
    result = rag_search(
        query_text="Why did net profit decline and what caused the decrease?",
        n_results=3,
    )
    print(f"Query   : {result['query']}")
    print(f"Sources : {result['sources']}")
    section("Retrieved context")
    print(result["formatted_context"])


# ── Test 2: RAG — company + year filter ───────────────────────────────────────

def test_rag_filtered() -> None:
    banner("TEST 2 — RAG Tool: company + year filter")
    result = rag_search(
        query_text="What caused the increase in operating expenses?",
        company="Meridian Corp",
        year=2023,
        n_results=2,
    )
    print(f"Query   : {result['query']}")
    print(f"Filters : company='Meridian Corp', year=2023")
    print(f"Sources : {result['sources']}")
    section("Retrieved context")
    print(result["formatted_context"])


# ── Test 3: RAG — section filter ─────────────────────────────────────────────

def test_rag_section_filter() -> None:
    banner("TEST 3 — RAG Tool: section_name filter")
    result = rag_search(
        query_text="talent hiring compensation wage inflation employee costs",
        section_name="MANAGEMENT DISCUSSION AND ANALYSIS",
        n_results=3,
    )
    print(f"Query   : {result['query']}")
    print(f"Filter  : section_name='MANAGEMENT DISCUSSION AND ANALYSIS'")
    print(f"Sources : {result['sources']}")
    section("Top hit")
    if result["hits"]:
        h = result["hits"][0]
        print(f"  {h['company']} FY{h['year']} (distance={h['distance']})")
        print(f"  {h['text'][:300]}...")


# ── Test 4: Financial Analysis — NovaTech 2023 ───────────────────────────────

def test_financial_analysis_novatech() -> None:
    banner("TEST 4 — Financial Analysis Tool: NovaTech Solutions 2023")
    result = analyze_company("NovaTech Solutions", 2023)
    if result["error"]:
        print(f"ERROR: {result['error']}")
        return
    print(result["formatted_analysis"])


# ── Test 5: Financial Analysis — Meridian 2023 ───────────────────────────────

def test_financial_analysis_meridian() -> None:
    banner("TEST 5 — Financial Analysis Tool: Meridian Corp 2023")
    result = analyze_company("Meridian Corp", 2023)
    if result["error"]:
        print(f"ERROR: {result['error']}")
        return
    print(result["formatted_analysis"])


# ── Test 6: Comparison — both companies, 2023 ────────────────────────────────

def test_comparison_cross_company() -> None:
    banner("TEST 6 — Comparison Tool: NovaTech vs Meridian (2023)")
    result = compare_companies(
        companies=["NovaTech Solutions", "Meridian Corp"],
        year=2023,
    )
    if result["error"]:
        print(f"ERROR: {result['error']}")
        return
    print(result["formatted_comparison"])


# ── Test 7: Comparison — Meridian YoY via two calls ──────────────────────────

def test_meridian_yoy() -> None:
    banner("TEST 7 — Meridian Corp: year-over-year via Financial Analysis")
    r2022 = analyze_company("Meridian Corp", 2022)
    r2023 = analyze_company("Meridian Corp", 2023)

    section("FY2022")
    m22 = r2022["metrics"]
    print(f"  Revenue        : {m22['revenue']:>10,.0f} Cr")
    print(f"  Net Profit     : {m22['net_profit']:>10,.0f} Cr")
    print(f"  Net Margin     : {m22['net_profit_margin']*100:>9.1f}%")
    print(f"  ROE            : {m22['roe']*100:>9.1f}%")
    print(f"  Current Ratio  : {m22['current_ratio']:>9.2f}")

    section("FY2023")
    m23 = r2023["metrics"]
    print(f"  Revenue        : {m23['revenue']:>10,.0f} Cr   ({m23['revenue_growth']*100:+.1f}% YoY)")
    print(f"  Net Profit     : {m23['net_profit']:>10,.0f} Cr   ({m23['net_profit_growth']*100:+.1f}% YoY)")
    print(f"  Net Margin     : {m23['net_profit_margin']*100:>9.1f}%")
    print(f"  ROE            : {m23['roe']*100:>9.1f}%")
    print(f"  Current Ratio  : {m23['current_ratio']:>9.2f}")

    section("Delta commentary")
    rev_g  = m23["revenue_growth"]   * 100
    np_g   = m23["net_profit_growth"] * 100
    mar_d  = (m23["net_profit_margin"] - m22["net_profit_margin"]) * 100
    cr_d   = m23["current_ratio"] - m22["current_ratio"]
    print(f"  Revenue grew {rev_g:+.1f}% but net profit fell {np_g:.1f}%")
    print(f"  Margin contracted {mar_d:.2f} percentage points")
    print(f"  Current ratio deteriorated by {cr_d:.2f} (liquidity pressure)")


# ── Runner ────────────────────────────────────────────────────────────────────

def main() -> None:
    test_rag_unfiltered()
    test_rag_filtered()
    test_rag_section_filter()
    test_financial_analysis_novatech()
    test_financial_analysis_meridian()
    test_comparison_cross_company()
    test_meridian_yoy()
    print("\n" + "=" * 64)
    print("  All Phase 3 tool tests complete.")
    print("=" * 64)


if __name__ == "__main__":
    main()
