"""
Query endpoint:
    POST /ask — run the LangGraph agent and return the analyst report
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from api.schemas import AskRequest, AskResponse
from agent.graph import run_agent

router = APIRouter(tags=["query"])


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    """
    Run the full LangGraph agent pipeline on the given question.

    Routing is handled automatically:
      rag_only        → ChromaDB semantic search
      analysis_only   → SQLite financial ratios
      comparison      → side-by-side company comparison
      rag_and_analysis → both

    The LLM synthesis (qwen2.5:3b via Ollama) generates the final report.
    Expect 1–3 minutes on CPU-only hardware.
    """
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty")

    try:
        state = run_agent(question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}")

    return AskResponse(
        question     = state["question"],
        route        = state["route"],
        companies    = state["companies"],
        years        = state["years"],
        final_report = state["final_report"],
        tool_context = state["tool_context"],
        error        = state.get("error"),
    )
