"""
Phase 4 integration test: runs 3 questions through the full agent graph
(router → tools → LLM synthesis).

Checks for Ollama availability first. If Ollama is down, shows tool output only.

Run:
    python -m agent.test_agent
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def _check_ollama() -> bool:
    import urllib.request
    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3)
        return True
    except Exception:
        return False


def _banner(n: int, question: str) -> None:
    print("\n" + "=" * 68)
    print(f"  Q{n}: {question}")
    print("=" * 68)


def main() -> None:
    from agent.graph import run_agent

    ollama_up = _check_ollama()
    if ollama_up:
        print("Ollama reachable — full synthesis enabled.")
    else:
        print("Ollama not reachable — tool outputs will be shown; LLM synthesis skipped.")

    questions = [
        # Q1 — rag_and_analysis: triggers RAG + financial analysis tools
        "Why did Meridian Corp's net profit decline in 2023, and what do the financial ratios show?",
        # Q2 — comparison: triggers comparison tool
        "Which company is financially stronger in 2023, NovaTech Solutions or Meridian Corp?",
        # Q3 — rag_only: qualitative, retrieves risk sections
        "What are the main risks facing NovaTech Solutions?",
    ]

    for i, q in enumerate(questions, 1):
        _banner(i, q)
        t0     = time.time()
        result = run_agent(q)
        elapsed = time.time() - t0

        print(f"\n  Route    : {result['route']}")
        print(f"  Companies: {result['companies']}")
        print(f"  Years    : {result['years']}")
        print(f"  Elapsed  : {elapsed:.1f}s")

        # Show tool context header (first 400 chars)
        ctx_preview = result["tool_context"][:400].replace("\n", "\n  ")
        print(f"\n  Tool context preview:\n  {ctx_preview}...")

        # Show final report
        report = result["final_report"]
        print("\n" + "-" * 68)
        print("  ANALYST REPORT")
        print("-" * 68)
        print(report)

    print("\n" + "=" * 68)
    print("  Phase 4 agent test complete.")
    print("=" * 68)


if __name__ == "__main__":
    main()
