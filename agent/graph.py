"""
LangGraph agent for the AI Financial Analyst.

Graph topology:
    START
      └─► router ──┬─► rag              ─┐
                   ├─► analysis          ├─► synthesis ──► END
                   ├─► comparison        │
                   └─► rag_and_analysis ─┘

Routing strategy:
  1. LLM call (qwen2.5:3b, num_predict=20) — interprets natural language
  2. Rule-based keyword fallback — if LLM fails or gives an invalid token

Public API (used by FastAPI and Streamlit):
    run_agent(question: str) -> AgentState
"""

from __future__ import annotations

import re
import sqlite3
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.graph import END, StateGraph

from agent.prompts import ROUTER_PROMPT, SYNTHESIS_HUMAN, SYNTHESIS_SYSTEM
from agent.state import AgentState
from tools.comparison_tool import compare_companies
from tools.financial_analysis_tool import analyze_company
from tools.rag_tool import rag_search

DEFAULT_DB     = PROJECT_ROOT / "data" / "financial.db"
DEFAULT_CHROMA = PROJECT_ROOT / "data" / "chroma_db"

VALID_ROUTES = frozenset({"rag_only", "analysis_only", "comparison", "rag_and_analysis"})

# ── Known-entity cache (loaded once at import time) ───────────────────────────

def _load_known_entities() -> tuple[list[str], list[int]]:
    try:
        conn = sqlite3.connect(str(DEFAULT_DB))
        companies = [r[0] for r in conn.execute(
            "SELECT DISTINCT company FROM financials ORDER BY company"
        ).fetchall()]
        years = sorted(r[0] for r in conn.execute(
            "SELECT DISTINCT year FROM financials ORDER BY year"
        ).fetchall())
        conn.close()
        return companies, years
    except Exception:
        return ["NovaTech Solutions", "Meridian Corp"], [2022, 2023]


KNOWN_COMPANIES, KNOWN_YEARS = _load_known_entities()


# ── Entity extraction (rule-based — company names are known a-priori) ─────────

def _extract_companies(question: str) -> list[str]:
    q = question.lower()
    found = []
    for company in KNOWN_COMPANIES:
        tokens = [t.lower() for t in company.split() if len(t) > 4]
        if company.lower() in q or any(t in q for t in tokens):
            found.append(company)
    # "both companies" / "all companies" with no specific name → default to full list
    if not found and ("both" in q or "all companies" in q) and "compan" in q:
        return list(KNOWN_COMPANIES)
    return found


def _extract_years(question: str) -> list[int]:
    raw = re.findall(r'\b(20\d{2})\b', question)
    return [int(y) for y in raw if int(y) in KNOWN_YEARS]


# ── Route classification ──────────────────────────────────────────────────────

def _rule_based_classify(question: str, companies: list[str]) -> str:
    """
    Keyword fallback classifier.  Used when the LLM router fails or Ollama is
    unavailable.  Only handles phrasings it was explicitly written for.
    """
    q = question.lower()

    comparison_kw = [
        "compare", "comparison", " vs ", "versus", "both companies",
        "which company", "financially healthier", "stronger", "better performing",
    ]
    rag_kw = [
        "why", "what caused", "reason", "explain", "risk", "strategy",
        "outlook", "describe", "how did", "what are", "management",
        "initiative", "programme", "program", "plan", "governance",
        "challenge", "major", "impact",
    ]
    analysis_kw = [
        "revenue", "profit margin", "net profit", "roe", "roa",
        "current ratio", "debt", "equity", "ratio", "metrics",
        "financial health", "performance", "ebitda", "return on",
        "leverage", "liquidity", "expense", "cost", "income",
        "operating", "earnings", "figures", "numbers",
    ]

    if len(companies) >= 2 or any(k in q for k in comparison_kw):
        return "comparison"

    has_rag      = any(k in q for k in rag_kw)
    has_analysis = any(k in q for k in analysis_kw)

    if has_rag and has_analysis:
        return "rag_and_analysis"
    if has_analysis:
        return "analysis_only"
    return "rag_only"


def _get_router_llm():
    """Minimal LLM for routing — tiny context, capped at 20 tokens output."""
    try:
        from langchain_ollama import ChatOllama
    except ImportError:
        from langchain_community.chat_models import ChatOllama
    return ChatOllama(
        model="qwen2.5:3b",
        base_url="http://localhost:11434",
        temperature=0,    # deterministic
        num_ctx=512,      # prompt is short; tiny KV cache keeps this fast
        num_predict=20,   # we only need one route token
    )


def _llm_classify_route(question: str) -> str | None:
    """
    Ask qwen2.5:3b to classify the route.

    Returns one of the four valid route strings, or None if the call fails
    or the model produces an unrecognisable response.  Caller should fall
    back to _rule_based_classify in the None case.
    """
    try:
        from langchain_core.messages import HumanMessage
        prompt   = ROUTER_PROMPT.format(question=question)
        response = _get_router_llm().invoke([HumanMessage(content=prompt)])
        raw      = response.content.strip().lower()
        # The model might output "rag_only.", "Route: analysis_only", etc.
        # Scan the response for the first valid route token.
        for route in VALID_ROUTES:
            if route in raw:
                return route
        return None   # model gave something unrecognisable
    except Exception:
        return None   # Ollama down or network error


def _classify_route(question: str, companies: list[str]) -> tuple[str, str]:
    """
    Primary entry point for route classification.

    Returns (route, method) where method is 'llm' or 'rule-fallback',
    so callers can log / test which path was taken.
    """
    llm_route = _llm_classify_route(question)
    if llm_route is not None:
        return llm_route, "llm"
    return _rule_based_classify(question, companies), "rule-fallback"


# ── LLM factory for synthesis ─────────────────────────────────────────────────

def _get_synthesis_llm():
    try:
        from langchain_ollama import ChatOllama
    except ImportError:
        from langchain_community.chat_models import ChatOllama
    return ChatOllama(
        model="qwen2.5:3b",
        base_url="http://localhost:11434",
        temperature=0.1,
        num_ctx=2048,
        num_predict=500,
    )


# ── Graph nodes ───────────────────────────────────────────────────────────────

def router_node(state: AgentState) -> dict:
    question  = state["question"]
    companies = _extract_companies(question)
    years     = _extract_years(question)
    route, method = _classify_route(question, companies)

    print(f"\n  [router]  route={route!r}  via={method}  companies={companies}  years={years}")
    return {"companies": companies, "years": years, "route": route}


def rag_node(state: AgentState) -> dict:
    companies = state["companies"]
    years     = state["years"]

    result = rag_search(
        query_text  = state["question"],
        company     = companies[0] if len(companies) == 1 else None,
        year        = years[0]     if len(years) == 1     else None,
        n_results   = 3,
        chroma_dir  = DEFAULT_CHROMA,
    )
    context = "=== ANNUAL REPORT EXCERPTS ===\n" + result["formatted_context"]
    print(f"  [rag]     {len(result['hits'])} chunks  sources={result['sources']}")
    return {"rag_result": result, "tool_context": context}


def analysis_node(state: AgentState) -> dict:
    companies = state["companies"] or [KNOWN_COMPANIES[0]]
    years     = state["years"]     or [max(KNOWN_YEARS)]

    results, parts = [], []
    for company in companies:
        for year in years:
            r = analyze_company(company, year)
            results.append(r)
            parts.append(r["formatted_analysis"])
            print(f"  [analysis] {company} FY{year}  error={r['error']}")

    context = "=== FINANCIAL ANALYSIS ===\n" + "\n\n".join(parts)
    return {"analysis_results": results, "tool_context": context}


def comparison_node(state: AgentState) -> dict:
    companies = state["companies"] if len(state["companies"]) >= 2 else KNOWN_COMPANIES
    year      = state["years"][0]  if state["years"]              else max(KNOWN_YEARS)

    result  = compare_companies(companies=companies, year=year)
    context = "=== COMPANY COMPARISON ===\n" + result["formatted_comparison"]
    print(f"  [comparison] companies={companies}  year={year}  error={result['error']}")
    return {"comparison_result": result, "tool_context": context}


def rag_and_analysis_node(state: AgentState) -> dict:
    rag_out      = rag_node(state)
    analysis_out = analysis_node(state)

    combined = rag_out["tool_context"] + "\n\n" + analysis_out["tool_context"]
    return {
        "rag_result":       rag_out["rag_result"],
        "analysis_results": analysis_out["analysis_results"],
        "tool_context":     combined,
    }


def synthesis_node(state: AgentState) -> dict:
    from langchain_core.messages import HumanMessage, SystemMessage

    prompt = SYNTHESIS_HUMAN.format(
        question     = state["question"],
        tool_context = state["tool_context"],
    )

    t0 = time.time()
    try:
        response = _get_synthesis_llm().invoke([
            SystemMessage(content=SYNTHESIS_SYSTEM),
            HumanMessage(content=prompt),
        ])
        report = response.content
    except Exception as exc:
        report = (
            f"[LLM synthesis unavailable — {exc}]\n\n"
            "Raw tool output:\n\n" + state["tool_context"]
        )

    elapsed = time.time() - t0
    print(f"  [synthesis] {len(report)} chars  ({elapsed:.1f}s)")
    return {"final_report": report}


# ── Graph assembly ────────────────────────────────────────────────────────────

def _build_graph():
    builder = StateGraph(AgentState)

    for name, fn in [
        ("router",           router_node),
        ("rag",              rag_node),
        ("analysis",         analysis_node),
        ("comparison",       comparison_node),
        ("rag_and_analysis", rag_and_analysis_node),
        ("synthesis",        synthesis_node),
    ]:
        builder.add_node(name, fn)

    builder.set_entry_point("router")

    builder.add_conditional_edges(
        "router",
        lambda s: s["route"],
        {
            "rag_only":         "rag",
            "analysis_only":    "analysis",
            "comparison":       "comparison",
            "rag_and_analysis": "rag_and_analysis",
        },
    )
    for tool_node in ("rag", "analysis", "comparison", "rag_and_analysis"):
        builder.add_edge(tool_node, "synthesis")

    builder.add_edge("synthesis", END)
    return builder.compile()


# Compiled graph — importable from FastAPI / Streamlit
graph = _build_graph()


# ── Public function ───────────────────────────────────────────────────────────

def run_agent(question: str) -> AgentState:
    """Run the full agent pipeline and return the final state."""
    initial: AgentState = {
        "question":          question,
        "companies":         [],
        "years":             [],
        "route":             "",
        "rag_result":        {},
        "analysis_results":  [],
        "comparison_result": {},
        "tool_context":      "",
        "final_report":      "",
        "error":             None,
    }
    return graph.invoke(initial)
