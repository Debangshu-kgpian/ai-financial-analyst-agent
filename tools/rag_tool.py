"""
Tool 1: RAG Tool

Semantic search over the ChromaDB annual_reports collection.
Filterable by company, year, and/or section_name.
Returns retrieved passages with source citations, formatted for LLM injection.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

DEFAULT_CHROMA = PROJECT_ROOT / "data" / "chroma_db"


def rag_search(
    query_text: str,
    company: str | None = None,
    year: int | None = None,
    section_name: str | None = None,
    n_results: int = 4,
    chroma_dir: str | Path = DEFAULT_CHROMA,
) -> dict:
    """
    Semantic search over annual report chunks in ChromaDB.

    Parameters
    ----------
    query_text   : Natural-language question or topic.
    company      : Optional metadata filter — e.g. "Meridian Corp".
    year         : Optional metadata filter — e.g. 2023.
    section_name : Optional metadata filter — e.g. "RISK FACTORS".
    n_results    : Number of chunks to retrieve.

    Returns
    -------
    {
        "query"            : str,
        "hits"             : list[dict],   # raw hit objects from embedder
        "formatted_context": str,          # citation-annotated block for LLM
        "sources"          : list[str],    # list of source citation strings
        "error"            : str | None,
    }
    """
    from ingestion.embedder import query as chroma_query

    try:
        hits = chroma_query(
            query_text=query_text,
            persist_dir=chroma_dir,
            n_results=n_results,
            company=company,
            year=year,
            section_name=section_name,
        )
    except Exception as exc:
        return {
            "query": query_text,
            "hits": [],
            "formatted_context": "",
            "sources": [],
            "error": str(exc),
        }

    if not hits:
        return {
            "query": query_text,
            "hits": [],
            "formatted_context": "No relevant passages found in the annual reports.",
            "sources": [],
            "error": None,
        }

    sections: list[str] = []
    sources: list[str] = []

    for h in hits:
        citation = f"{h['company']}, FY{h['year']}, {h['section_name']}"
        sources.append(citation)
        sections.append(f"[Source: {citation}]\n{h['text']}")

    return {
        "query": query_text,
        "hits": hits,
        "formatted_context": "\n\n".join(sections),
        "sources": sources,
        "error": None,
    }
