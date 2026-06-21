"""
Phase 2 orchestrator: chunk + embed + store all ingested PDFs into ChromaDB.

Reads raw text from the pdf_documents SQLite table (written in Phase 1),
section-chunks it, embeds with all-MiniLM-L6-v2, and upserts into ChromaDB.

Standalone run:
    python -m ingestion.embed_pipeline

Public function used by FastAPI upload endpoint (Phase 5):
    process_pdf(company, year, raw_text, chroma_dir)
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.chunker  import chunk_all_from_db, chunk_document
from ingestion.embedder import embed_and_store, query

DEFAULT_DB     = PROJECT_ROOT / "data" / "financial.db"
DEFAULT_CHROMA = PROJECT_ROOT / "data" / "chroma_db"


def process_pdf(
    company: str,
    year: int,
    raw_text: str,
    chroma_dir: str | Path = DEFAULT_CHROMA,
) -> int:
    """
    Chunk and embed a single PDF document. Called by the FastAPI upload endpoint.
    Returns the number of chunks stored.
    """
    chunks = chunk_document(raw_text, company, year)
    return embed_and_store(chunks, chroma_dir)


def build_vector_store(
    db_path: Path = DEFAULT_DB,
    chroma_dir: Path = DEFAULT_CHROMA,
) -> list[dict]:
    """Chunk and embed all PDFs from SQLite. Returns all chunk dicts."""
    print("Chunking PDF documents from SQLite...")
    chunks = chunk_all_from_db(db_path)

    print(f"\nChunk distribution ({len(chunks)} total):")
    dist = Counter(
        f"{c['company']} {c['year']:4d}  |  {c['section_name']}"
        for c in chunks
    )
    for key in sorted(dist):
        print(f"  {dist[key]:2d}x  {key}")

    print(f"\nEmbedding and storing into ChromaDB...")
    n = embed_and_store(chunks, chroma_dir)
    print(f"  Done — {n} chunks stored in {chroma_dir}")

    return chunks


# ── Verification queries ──────────────────────────────────────────────────────

def _verify(chroma_dir: Path) -> None:
    print("\n" + "=" * 66)
    print("VERIFICATION QUERIES")
    print("=" * 66)

    tests = [
        {
            "label":   "Profit decline cause (Meridian 2023, no filter)",
            "query":   "What caused the net profit to decline and decrease?",
            "filters": {},
        },
        {
            "label":   "Profit decline cause (Meridian Corp 2023, with filters)",
            "query":   "What caused the net profit to decline?",
            "filters": {"company": "Meridian Corp", "year": 2023},
        },
        {
            "label":   "NovaTech margin compression (MD&A filter)",
            "query":   "Why did profit margin compress or fall?",
            "filters": {"company": "NovaTech Solutions",
                        "section_name": "MANAGEMENT DISCUSSION AND ANALYSIS"},
        },
        {
            "label":   "Risk factors — any company",
            "query":   "What are the major business risks and threats?",
            "filters": {"section_name": "RISK FACTORS"},
        },
        {
            "label":   "AI and generative AI strategy",
            "query":   "artificial intelligence generative AI investment GenAI",
            "filters": {},
        },
    ]

    for test in tests:
        f = test["filters"]
        hits = query(
            query_text   = test["query"],
            persist_dir  = chroma_dir,
            n_results    = 2,
            company      = f.get("company"),
            year         = f.get("year"),
            section_name = f.get("section_name"),
        )
        print(f"\n  [{test['label']}]")
        print(f"  Query : \"{test['query']}\"")
        for i, h in enumerate(hits, 1):
            snippet = h["text"][:130].replace("\n", " ")
            print(f"  Hit {i}: {h['company']} {h['year']} | {h['section_name']}"
                  f"  (dist={h['distance']})")
            print(f"         \"{snippet}...\"")


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    db_path    = DEFAULT_DB
    chroma_dir = DEFAULT_CHROMA

    print(f"Database  : {db_path}")
    print(f"ChromaDB  : {chroma_dir}\n")

    build_vector_store(db_path, chroma_dir)
    _verify(chroma_dir)

    print("\nPhase 2 complete.")


if __name__ == "__main__":
    main()
