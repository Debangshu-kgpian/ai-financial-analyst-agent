"""AgentState TypedDict — the single shared state object passed between all graph nodes."""

from __future__ import annotations

from typing import TypedDict


class AgentState(TypedDict):
    question:          str
    companies:         list[str]    # extracted from the question
    years:             list[int]    # extracted from the question
    route:             str          # rag_only | analysis_only | comparison | rag_and_analysis
    rag_result:        dict         # raw output from rag_tool
    analysis_results:  list[dict]   # one entry per company-year from financial_analysis_tool
    comparison_result: dict         # output from comparison_tool
    tool_context:      str          # aggregated formatted context sent to the LLM
    final_report:      str          # LLM-generated analyst report
    error:             str | None
