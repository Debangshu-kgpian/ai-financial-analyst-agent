"""
Phase 4 Eval — two sections:

  Section 1 (STANDARD): 8 questions with expected routing — verifies the LLM
    router handles well-formed financial questions correctly.

  Section 2 (TRICKY): 4 questions that keyword matching gets wrong — shows the
    LLM router reasoning about natural language that has no matching keywords.

Run:
    python -m eval.eval_questions
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agent.graph import (
    _classify_route,
    _extract_companies,
    _extract_years,
    _llm_classify_route,
    _rule_based_classify,
)

# ── Section 1: standard test cases ───────────────────────────────────────────

TEST_CASES = [
    {
        "id": 1,
        "question": "Why did Meridian Corp's net profit decline so sharply in 2023?",
        "expected_route":     "rag_and_analysis",
        "expected_companies": ["Meridian Corp"],
        "expected_years":     [2023],
    },
    {
        "id": 2,
        "question": "What are the major risk factors facing NovaTech Solutions?",
        "expected_route":     "rag_only",
        "expected_companies": ["NovaTech Solutions"],
        "expected_years":     [],
    },
    {
        "id": 3,
        "question": "Compare the financial performance of NovaTech Solutions and Meridian Corp in 2023.",
        "expected_route":     "comparison",
        "expected_companies": ["NovaTech Solutions", "Meridian Corp"],
        "expected_years":     [2023],
    },
    {
        "id": 4,
        "question": "What is NovaTech's return on equity, current ratio, and debt-to-equity for 2023?",
        "expected_route":     "analysis_only",
        "expected_companies": ["NovaTech Solutions"],
        "expected_years":     [2023],
    },
    {
        "id": 5,
        "question": "Which company is financially healthier — NovaTech or Meridian?",
        "expected_route":     "comparison",
        "expected_companies": ["NovaTech Solutions", "Meridian Corp"],
        "expected_years":     [],
    },
    {
        "id": 6,
        "question": "Explain the reasons behind Meridian Corp's increase in operating expenses in 2023.",
        "expected_route":     "rag_and_analysis",
        "expected_companies": ["Meridian Corp"],
        "expected_years":     [2023],
    },
    {
        "id": 7,
        "question": "What is NovaTech Solutions' AI and technology strategy?",
        "expected_route":     "rag_only",
        "expected_companies": ["NovaTech Solutions"],
        "expected_years":     [],
    },
    {
        "id": 8,
        "question": "Compare revenue growth and profit margins of both companies across 2022 and 2023.",
        "expected_route":     "comparison",
        "expected_companies": ["NovaTech Solutions", "Meridian Corp"],
        "expected_years":     [2022, 2023],
    },
]

# ── Section 2: tricky questions that keyword matching gets wrong ──────────────
#
# expected_route is what a human analyst would choose.
# rule_route shows what the keyword matcher produces — the wrong answer.
# llm_route is filled in at runtime.

TRICKY_CASES = [
    {
        "id": "T1",
        "question": "Who would you invest in?",
        "human_expected": "comparison",
        "rule_baseline":  "rag_only",   # no comparison keywords, no company names
        "notes": "No keywords or company names — pure inference from context",
    },
    {
        "id": "T2",
        "question": "Give me a breakdown of NovaTech's balance sheet strength",
        "human_expected": "analysis_only",
        "rule_baseline":  "rag_only",   # 'balance sheet' not in analysis_kw
        "notes": "'balance sheet' is a financial term with no keyword match",
    },
    {
        "id": "T3",
        "question": "Tell me which firm is doing better",
        "human_expected": "comparison",
        "rule_baseline":  "rag_only",   # 'doing better' not in comparison_kw
        "notes": "Comparison intent but no explicit comparison keyword",
    },
    {
        "id": "T4",
        "question": "Is Meridian's spending getting out of control?",
        "human_expected": "rag_and_analysis",
        "rule_baseline":  "rag_only",   # 'spending' matches nothing useful
        "notes": "Implies looking at cost trends (analysis) + qualitative reasons (rag)",
    },
]


# ── Runners ───────────────────────────────────────────────────────────────────

def run_standard_eval() -> tuple[int, int]:
    passed = failed = 0

    w = 100
    print("\n" + "=" * w)
    print("SECTION 1 — STANDARD ROUTING EVAL (8 questions, LLM router)")
    print("=" * w)
    header = f"{'#':<4} {'Question':<52} {'Expected':<20} {'Got':<20} {'Via':<14} {'OK?'}"
    print(header)
    print("-" * w)

    for tc in TEST_CASES:
        q         = tc["question"]
        companies = _extract_companies(q)
        years     = _extract_years(q)
        route, method = _classify_route(q, companies)

        route_ok   = route == tc["expected_route"]
        company_ok = set(companies) == set(tc["expected_companies"])
        year_ok    = set(years) == set(tc["expected_years"])
        all_ok     = route_ok and company_ok and year_ok

        status = "PASS" if all_ok else "FAIL"
        (passed if all_ok else failed).__class__  # just for counting below
        if all_ok:
            passed += 1
        else:
            failed += 1

        q_short = q[:50] + ".." if len(q) > 50 else q
        print(f"[{tc['id']}] {q_short:<52} {tc['expected_route']:<20} {route:<20} {method:<14} {status}")

        if not all_ok:
            if not route_ok:
                print(f"      ROUTE    expected={tc['expected_route']!r}  got={route!r}")
            if not company_ok:
                print(f"      COMPANY  expected={tc['expected_companies']}  got={companies}")
            if not year_ok:
                print(f"      YEARS    expected={tc['expected_years']}  got={years}")

    print("-" * w)
    print(f"Result: {passed}/{len(TEST_CASES)} passed\n")
    return passed, failed


def run_tricky_eval() -> None:
    w = 100
    print("=" * w)
    print("SECTION 2 — TRICKY QUESTIONS (keyword baseline vs LLM router)")
    print("Each of these routes to 'rag_only' under keyword matching.")
    print("=" * w)
    header = f"{'#':<4} {'Question':<44} {'Human':<20} {'Keyword':<16} {'LLM':<20} {'LLM OK?'}"
    print(header)
    print("-" * w)

    for tc in TRICKY_CASES:
        q          = tc["question"]
        companies  = _extract_companies(q)
        rule_route = _rule_based_classify(q, companies)
        llm_route  = _llm_classify_route(q)  # may be None if Ollama is down

        llm_display = llm_route if llm_route else "(no response)"
        llm_ok = "YES" if llm_route == tc["human_expected"] else (
                  "PARTIAL" if llm_route and llm_route != tc["rule_baseline"] else "NO")

        q_short = q[:42] + ".." if len(q) > 42 else q
        print(f"[{tc['id']}] {q_short:<44} {tc['human_expected']:<20} {rule_route:<16} {llm_display:<20} {llm_ok}")

    print("-" * w)
    print("Notes:")
    for tc in TRICKY_CASES:
        print(f"  [{tc['id']}] {tc['notes']}")
    print()


def main() -> None:
    passed, failed = run_standard_eval()
    run_tricky_eval()

    if failed == 0:
        print("Section 1: all standard cases passed.")
    else:
        print(f"Section 1: {failed} case(s) need attention.")


if __name__ == "__main__":
    main()
