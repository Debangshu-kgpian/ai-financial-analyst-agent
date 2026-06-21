"""Pydantic request / response models for the FastAPI backend."""

from __future__ import annotations

from pydantic import BaseModel, Field


# ── Requests ──────────────────────────────────────────────────────────────────

class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, description="The financial question to answer")


# ── Responses ─────────────────────────────────────────────────────────────────

class UploadPDFResponse(BaseModel):
    status:          str
    company:         str
    year:            int
    filename:        str
    chunks_embedded: int


class UploadCSVResponse(BaseModel):
    status:         str
    company:        str
    year:           int
    statement_type: str
    filename:       str
    rows_written:   int


class StatusResponse(BaseModel):
    companies:    list[str]
    years:        list[int]
    total_chunks: int


class AskResponse(BaseModel):
    question:     str
    route:        str
    companies:    list[str]
    years:        list[int]
    final_report: str
    tool_context: str
    error:        str | None = None
