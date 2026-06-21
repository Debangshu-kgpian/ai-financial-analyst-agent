"""
Streamlit frontend for the AI Financial Analyst Agent.

Start:
    streamlit run ui/app.py

Expects the FastAPI backend running at BACKEND_URL (default http://localhost:8000).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title = "AI Financial Analyst",
    page_icon  = "chart_with_upwards_trend",
    layout     = "wide",
)

# ── Session state ─────────────────────────────────────────────────────────────

if "messages" not in st.session_state:
    # Each entry: {"role": "user"|"assistant", "content": str|dict}
    st.session_state["messages"] = []

# ── Backend helpers ───────────────────────────────────────────────────────────

def _check_backend() -> bool:
    try:
        return requests.get(f"{BACKEND_URL}/health", timeout=3).status_code == 200
    except Exception:
        return False


def _get_status() -> dict | None:
    try:
        r = requests.get(f"{BACKEND_URL}/upload/status", timeout=5)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def _upload_file(endpoint: str, file, mime: str) -> dict:
    resp = requests.post(
        f"{BACKEND_URL}/upload/{endpoint}",
        files={"file": (file.name, file.getvalue(), mime)},
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()


def _ask(question: str) -> dict:
    resp = requests.post(
        f"{BACKEND_URL}/ask",
        json={"question": question},
        timeout=600,
    )
    resp.raise_for_status()
    return resp.json()


# ── Result renderer ───────────────────────────────────────────────────────────

def _render_result(result: dict) -> None:
    """Render a completed agent result inside a chat bubble."""
    # Route / entity metadata
    companies = ", ".join(result["companies"]) if result["companies"] else "all companies"
    years     = ", ".join(str(y) for y in result["years"]) if result["years"] else "all years"

    st.markdown(
        f"**Route:** `{result['route']}` &nbsp;|&nbsp; "
        f"**Detected:** {companies} &nbsp;|&nbsp; "
        f"**Years:** {years}"
    )

    if result.get("error"):
        st.warning(f"Partial result — {result['error']}")

    st.divider()

    # Main report (markdown from LLM)
    st.markdown(result["final_report"])

    # Collapsible source data
    with st.expander("View retrieved source data"):
        st.text(result["tool_context"])


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("AI Financial Analyst")
    st.caption("LangGraph + qwen2.5:3b + ChromaDB + SQLite")

    # Backend status
    backend_up = _check_backend()
    if backend_up:
        st.success("Backend connected")
    else:
        st.error("Backend offline")
        st.code("uvicorn api.main:app --port 8000", language="bash")

    st.divider()

    # Data status
    st.subheader("Loaded Data")
    status = _get_status()
    if status and status["companies"]:
        for company in status["companies"]:
            st.markdown(f"- **{company}**")
        st.caption(
            f"Years: {', '.join(str(y) for y in status['years'])}   "
            f"| {status['total_chunks']} chunks in vector store"
        )
    else:
        st.info("No data loaded yet.")

    if st.button("Refresh status"):
        st.rerun()

    if st.session_state["messages"] and st.button("Clear conversation"):
        st.session_state["messages"] = []
        st.rerun()

    st.divider()

    # PDF upload
    st.subheader("Upload Annual Report (PDF)")
    st.caption("Filename must follow: `Company_Name_YYYY.pdf`")
    pdf_file = st.file_uploader(
        "PDF", type=["pdf"],
        label_visibility="collapsed",
        key="pdf_uploader",
    )
    if pdf_file:
        if st.button("Upload PDF", type="primary", disabled=not backend_up):
            with st.spinner(f"Uploading {pdf_file.name}..."):
                try:
                    d = _upload_file("pdf", pdf_file, "application/pdf")
                    st.success(
                        f"{d['company']} {d['year']} — "
                        f"{d['chunks_embedded']} chunks embedded"
                    )
                    st.rerun()
                except requests.HTTPError as e:
                    detail = e.response.json().get("detail", str(e))
                    st.error(detail)
                except Exception as e:
                    st.error(str(e))

    st.divider()

    # CSV upload
    st.subheader("Upload Financial CSV")
    st.caption("Filename: `Company_Name_YYYY_statement_type.csv`")
    csv_file = st.file_uploader(
        "CSV", type=["csv"],
        label_visibility="collapsed",
        key="csv_uploader",
    )
    if csv_file:
        if st.button("Upload CSV", type="primary", disabled=not backend_up):
            with st.spinner(f"Uploading {csv_file.name}..."):
                try:
                    d = _upload_file("csv", csv_file, "text/csv")
                    st.success(
                        f"{d['company']} {d['year']} — "
                        f"{d['statement_type']} ({d['rows_written']} rows)"
                    )
                    st.rerun()
                except requests.HTTPError as e:
                    detail = e.response.json().get("detail", str(e))
                    st.error(detail)
                except Exception as e:
                    st.error(str(e))

# ── Main chat area ────────────────────────────────────────────────────────────

st.header("Financial Analyst Chat")
st.caption(
    "Ask any question about the loaded annual reports. "
    "The agent routes automatically: RAG search, financial ratio analysis, "
    "company comparison, or a combination."
)

# Render conversation history
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.write(msg["content"])
        else:
            _render_result(msg["content"])

# Chat input (fixed at bottom of page)
if question := st.chat_input(
    "Ask a financial question...",
    disabled=not backend_up,
):
    # Add and render user turn immediately
    st.session_state["messages"].append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    # Get and render assistant turn
    with st.chat_message("assistant"):
        with st.spinner("Analyzing... this may take 1-3 minutes on CPU"):
            try:
                result = _ask(question)
                _render_result(result)
                st.session_state["messages"].append(
                    {"role": "assistant", "content": result}
                )
            except requests.exceptions.Timeout:
                st.error("Request timed out (10 min limit). Try a shorter question.")
            except requests.HTTPError as e:
                detail = e.response.json().get("detail", str(e))
                st.error(f"Agent error: {detail}")
            except Exception as e:
                st.error(f"Connection error: {e}")
