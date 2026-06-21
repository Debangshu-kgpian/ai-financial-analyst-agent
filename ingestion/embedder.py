"""
ChromaDB embedding storage and retrieval.

Embedding model: HuggingFace all-MiniLM-L6-v2 via sentence-transformers
  - 33M params, ~80MB download, CPU-friendly
  - 384-dim output, 256-token max sequence length (~1000 chars)

The SentenceTransformer model is cached as a module-level singleton so it
is loaded once per process (important under FastAPI).
"""

from __future__ import annotations

from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "annual_reports"

_model: SentenceTransformer | None = None


# ── Model + collection access ─────────────────────────────────────────────────

def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print(f"  Loading embedding model '{EMBEDDING_MODEL}' (first call only)...")
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def get_collection(persist_dir: str | Path) -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(persist_dir))
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


# ── Write path ────────────────────────────────────────────────────────────────

def embed_and_store(chunks: list[dict], persist_dir: str | Path) -> int:
    """
    Encode chunk texts and upsert into the ChromaDB collection.

    Chunk dicts must have keys: id, text, company, year, section_name.
    Returns the number of chunks stored.
    """
    if not chunks:
        return 0

    model      = get_model()
    texts      = [c["text"] for c in chunks]
    ids        = [c["id"]   for c in chunks]
    metadatas  = [
        {
            "company":      c["company"],
            "year":         int(c["year"]),   # ensure int, not numpy int
            "section_name": c["section_name"],
        }
        for c in chunks
    ]

    print(f"  Encoding {len(texts)} chunks with {EMBEDDING_MODEL}...")
    embeddings = model.encode(texts, batch_size=32, show_progress_bar=False).tolist()

    collection = get_collection(persist_dir)
    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(chunks)


# ── Read / query path (used by RAG tool in Phase 3) ──────────────────────────

def query(
    query_text: str,
    persist_dir: str | Path,
    n_results: int = 5,
    company: str | None = None,
    year: int | None = None,
    section_name: str | None = None,
) -> list[dict]:
    """
    Semantic search over the annual_reports ChromaDB collection.

    All metadata filters are optional and ANDed together.

    Returns
    -------
    List of hit dicts:
        {
            "text"        : str,
            "company"     : str,
            "year"        : int,
            "section_name": str,
            "distance"    : float,  # cosine distance, lower = more similar
        }
    """
    model = get_model()
    query_embedding = model.encode([query_text]).tolist()[0]

    # Build ChromaDB where clause — must be None (not {}) when no filters
    conditions: list[dict] = []
    if company:
        conditions.append({"company": {"$eq": company}})
    if year is not None:
        conditions.append({"year": {"$eq": int(year)}})
    if section_name:
        conditions.append({"section_name": {"$eq": section_name}})

    if len(conditions) == 0:
        where = None
    elif len(conditions) == 1:
        where = conditions[0]
    else:
        where = {"$and": conditions}

    collection = get_collection(persist_dir)

    # Clamp n_results to collection size to avoid ChromaDB error
    total = collection.count()
    n_results = min(n_results, max(total, 1))

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    hits: list[dict] = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        hits.append({
            "text":         doc,
            "company":      meta["company"],
            "year":         meta["year"],
            "section_name": meta["section_name"],
            "distance":     round(float(dist), 4),
        })

    return hits
