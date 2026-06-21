"""
FastAPI application entry point.

Start the server:
    uvicorn api.main:app --reload --port 8000

Endpoints:
    GET  /health       — liveness check
    GET  /upload/status — loaded companies + chunk count
    POST /upload/pdf   — ingest a PDF annual report
    POST /upload/csv   — ingest a financial CSV
    POST /ask          — run the LangGraph agent
    GET  /docs         — auto-generated Swagger UI
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import ingest, query

app = FastAPI(
    title       = "AI Financial Analyst API",
    description = "LangGraph agent over ChromaDB + SQLite financial data.",
    version     = "1.0.0",
)

# Allow all origins for local development (Streamlit on :8501 → FastAPI on :8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

app.include_router(ingest.router)
app.include_router(query.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
