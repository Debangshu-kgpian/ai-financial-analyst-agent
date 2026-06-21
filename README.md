# AI Financial Analyst Agent

An end-to-end GenAI application that answers natural-language questions about company annual reports. It combines a retrieval-augmented generation (RAG) pipeline over PDF documents with structured financial ratio analysis from CSV data, orchestrated by a LangGraph agent that routes each question to the appropriate tool(s) and synthesises a structured analyst report.

Built entirely on open-source, locally-running components — no API keys, no cloud services, no GPU required.

---

## Architecture

```
                          DATA INGESTION
  ┌────────────────────────────────────────────────────────────────┐
  │                                                                │
  │  PDF Annual Reports                                            │
  │    └─ pypdf text extraction                                    │
  │         └─ Section-aware chunker  (regex on numbered headings) │
  │              └─ all-MiniLM-L6-v2 embeddings                   │
  │                   └─ ChromaDB  (local persistent vector store) │
  │                                                                │
  │  Financial CSVs  ──  pandas parser  ──  SQLite                 │
  │                         (normalised financials table)          │
  └────────────────────────────┬───────────────────────────────────┘
                               │
                         LANGGRAPH AGENT
  ┌────────────────────────────▼───────────────────────────────────┐
  │                                                                │
  │  Router Node  (qwen2.5:3b)                                     │
  │    Classifies the question into one of four routes:            │
  │                                                                │
  │    rag_only ──────────────┐                                    │
  │    analysis_only ─────────┤                                    │
  │    comparison ────────────┼──► Tool Node(s)                    │
  │    rag_and_analysis ──────┘     │                              │
  │                                 │  ChromaDB semantic search    │
  │                                 │  SQLite ratio calculations   │
  │                                 │  Side-by-side comparison     │
  │                                 │                              │
  │                          Synthesis Node  (qwen2.5:3b)          │
  │                            Generates structured markdown report │
  └────────────────────────────┬───────────────────────────────────┘
                               │
                          API + UI LAYER
  ┌────────────────────────────▼───────────────────────────────────┐
  │                                                                │
  │  FastAPI  (port 8000)                                          │
  │    POST /ask            run the agent, return report + metadata│
  │    POST /upload/pdf     ingest a new PDF into SQLite + ChromaDB│
  │    POST /upload/csv     ingest financial CSV into SQLite        │
  │    GET  /upload/status  loaded companies, years, chunk count   │
  │                                                                │
  │  Streamlit  (port 8501)                                        │
  │    Chat interface  ──  file upload sidebar  ──  markdown report│
  └────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Component | Technology | Why |
|---|---|---|
| LLM | qwen2.5:3b via Ollama | Runs fully on CPU (no GPU needed); 3B parameters fit in ~2 GB RAM; competitive quality for a small model |
| Agent framework | LangGraph | Explicit state graph with typed edges gives deterministic, inspectable routing — vs. LangChain's black-box agent loops |
| Vector store | ChromaDB | Local persistent client, cosine similarity, per-chunk metadata filtering (company, year, section); no external server |
| Embeddings | all-MiniLM-L6-v2 (sentence-transformers) | 384-dim, ~80 MB, fast CPU inference; trained on semantic similarity — matches well to annual report prose |
| Structured store | SQLite | Financial ratios need exact arithmetic, not semantic search; a normalised relational schema prevents the duplication and consistency issues that arise from storing tables as free text |
| Backend | FastAPI | Automatic OpenAPI/Swagger docs, Pydantic request validation, async-ready; minimal boilerplate |
| Frontend | Streamlit | `st.chat_message` and `st.file_uploader` cover the full use case in ~150 lines; hot-reload during development |
| PDF extraction | pypdf | Pure Python, no system dependencies; sufficient for programmatically generated and well-structured PDFs |
| Data generation | reportlab | Produces PDFs with deterministic heading styles, enabling reliable section detection downstream |

---

## Project Structure

```
AI_Financial_Analyst_Agent/
│
├── synthetic/
│   ├── generate_synthetic_data.py   # generates 4 PDFs + 8 CSVs (2 companies x 2 years)
│   ├── sample_pdfs/
│   └── sample_csvs/
│
├── ingestion/
│   ├── pdf_extractor.py             # pypdf text extraction, filename -> company/year
│   ├── csv_parser.py                # parses financial CSVs into (line_item, value) rows
│   ├── db_writer.py                 # SQLite schema + read/write helpers
│   ├── chunker.py                   # section-aware chunking with overlap
│   ├── embedder.py                  # ChromaDB storage and semantic query
│   ├── ingest.py                    # orchestrator: PDF + CSV -> SQLite
│   └── embed_pipeline.py            # orchestrator: SQLite -> ChromaDB
│
├── tools/
│   ├── rag_tool.py                  # ChromaDB semantic search, returns formatted context
│   ├── financial_analysis_tool.py   # 9 financial ratios from SQLite
│   ├── comparison_tool.py           # side-by-side table + winner assessment
│   └── test_tools.py                # standalone tool tests (7 cases, all pass)
│
├── agent/
│   ├── state.py                     # AgentState TypedDict
│   ├── prompts.py                   # router prompt (with per-route examples) + synthesis prompt
│   ├── graph.py                     # LangGraph StateGraph: router -> tools -> synthesis
│   └── test_agent.py                # 3-question integration test
│
├── api/
│   ├── main.py                      # FastAPI app + CORS middleware
│   ├── schemas.py                   # Pydantic request/response models
│   └── routers/
│       ├── ingest.py                # /upload/pdf, /upload/csv, /status
│       └── query.py                 # /ask
│
├── ui/
│   └── app.py                       # Streamlit chat UI
│
├── eval/
│   └── eval_questions.py            # routing eval: 8 standard + 4 tricky questions
│
├── data/
│   ├── financial.db                 # SQLite database (git-ignored)
│   └── chroma_db/                   # ChromaDB vector store (git-ignored)
│
├── .env
└── requirements.txt
```

---

## Setup

### Prerequisites

- Python 3.12
- [Ollama](https://ollama.com/) installed and running
- Conda (recommended on Windows for PyTorch)

### 1. Pull the LLM

```bash
ollama pull qwen2.5:3b
```

Verify it works:

```bash
ollama run qwen2.5:3b "Hello"
```

### 2. Clone and install dependencies

```bash
git clone <repo-url>
cd AI_Financial_Analyst_Agent
pip install -r requirements.txt
```

**Windows only — PyTorch DLL issue:** `pip install torch` pulls a version that fails on Windows with a DLL initialisation error. Install via conda instead:

```bash
conda install -c pytorch pytorch cpuonly -y
```

### 3. Generate synthetic data

```bash
python -m synthetic.generate_synthetic_data
```

Creates 4 PDFs and 8 CSVs under `synthetic/sample_pdfs/` and `synthetic/sample_csvs/` for two fictional companies (NovaTech Solutions and Meridian Corp) across FY2022 and FY2023.

### 4. Run the ingestion pipeline

```bash
# Step 1: extract PDF text + parse CSVs -> SQLite
python -m ingestion.ingest

# Step 2: chunk + embed PDFs -> ChromaDB
python -m ingestion.embed_pipeline
```

Expected output: 4 PDFs ingested, 8 CSVs ingested, 33 chunks stored in ChromaDB.

### 5. Start the backend

```bash
# Set UTF-8 output encoding on Windows
set PYTHONIOENCODING=utf-8         # cmd.exe
$env:PYTHONIOENCODING = "utf-8"    # PowerShell

uvicorn api.main:app --port 8000
```

Swagger UI available at [http://localhost:8000/docs](http://localhost:8000/docs).

### 6. Start the frontend

In a second terminal:

```bash
streamlit run ui/app.py --server.port 8501
```

Open [http://localhost:8501](http://localhost:8501).

---

## Running the Evaluation

### Routing eval (fast, ~3 minutes)

Tests 8 standard questions + 4 tricky natural-language questions where keyword matching fails. The LLM router handles all 12 correctly.

```bash
python -m eval.eval_questions
```

```
SECTION 1 — STANDARD ROUTING EVAL (8 questions, LLM router)
[1] Why did Meridian Corp's net profit decline...   rag_and_analysis   PASS
[2] What are the major risk factors facing...       rag_only           PASS
[3] Compare the financial performance of...         comparison         PASS
[4] What is NovaTech's return on equity...          analysis_only      PASS
[5] Which company is financially healthier...       comparison         PASS
[6] Explain the reasons behind Meridian Corp's...   rag_and_analysis   PASS
[7] What is NovaTech Solutions' AI strategy...      rag_only           PASS
[8] Compare revenue growth and profit margins...    comparison         PASS
Result: 8/8 passed

SECTION 2 — TRICKY QUESTIONS (keyword baseline vs LLM router)
[T1] Who would you invest in?                       comparison         YES (LLM)
[T2] Give me a breakdown of NovaTech's balance...   analysis_only      YES (LLM)
[T3] Tell me which firm is doing better             comparison         YES (LLM)
[T4] Is Meridian's spending getting out of control? rag_and_analysis   YES (LLM)
```

### Agent integration test (slow, ~10 minutes on CPU)

Runs three full questions through the complete pipeline including LLM synthesis.

```bash
python -m agent.test_agent
```

---

## Key Design Decisions

### LLM-based routing with rule-based fallback

The agent router sends each question to `qwen2.5:3b` with a prompt that lists the four routes with concrete labelled examples. This handles natural language that keyword matching would silently misclassify — e.g. *"Who would you invest in?"* routes correctly to `comparison` despite containing none of the obvious comparison keywords. If Ollama is unreachable or the model returns an unrecognisable token, the system falls back to a deterministic keyword classifier, so the pipeline degrades gracefully rather than crashing.

### Hybrid retrieval: ChromaDB for prose, SQLite for numbers

Financial ratio calculations (ROE, debt-to-equity, revenue growth) require exact arithmetic over structured data. Storing them as embedded text and retrieving by semantic similarity would introduce imprecision and make ratio cross-checking unreliable. Instead, structured data lives in a normalised SQLite table (`company, year, statement_type, line_item, value`) queried with exact SQL, while qualitative annual report prose is stored in ChromaDB and retrieved by semantic similarity. Each tool draws from the appropriate store.

### Section-aware chunking, not fixed-size

PDF text is split on numbered ALL-CAPS headings (e.g. `3. MANAGEMENT DISCUSSION AND ANALYSIS`) detected by regex, so each chunk maps to a named section of the report. This means metadata filters like `section_name="RISK FACTORS"` work reliably, and the LLM receives coherent section-level context rather than arbitrary mid-sentence splits. Sections longer than 1,000 characters are sub-chunked with 100-character overlap to preserve sentence continuity at boundaries.

### Normalised SQLite schema

Financial statements are stored as individual `(line_item, value)` rows rather than denormalised column-per-metric tables. A `UNIQUE(company, year, statement_type, line_item)` constraint enforces idempotent re-ingestion and prevents duplicate entries when a file is re-uploaded. Financial ratio functions query individual line items by name (`SELECT value FROM financials WHERE line_item = 'Net Profit'`), making them robust to changes in statement structure.

### Prompt engineering for a 3B model

A 3B-parameter model on CPU cannot reliably follow abstract route descriptions. The router prompt includes one or two concrete labelled examples per route, including a deliberately confusing case that shows where `rag_only` ends and `rag_and_analysis` begins. This raised routing accuracy from 6/8 to 8/8 on the standard eval and from 0/4 to 4/4 on tricky cases. The synthesis prompt similarly constrains output format with explicit section headers, preventing the model from generating freeform text that is harder to render in the UI.

### Module-level embedding model singleton

`sentence-transformers` takes ~2 seconds to load `all-MiniLM-L6-v2` from disk. The model is instantiated once at module level and reused across all encode calls in the same process. This avoids reloading weights on every chunk batch during ingestion (which would add minutes to the pipeline) and on every RAG query during inference.

---

## Hardware Notes

Developed and tested on an Intel i3-1315U with 7.6 GB RAM and no dedicated GPU. LLM inference runs entirely on CPU via Ollama.

| Operation | Approximate time |
|---|---|
| Full ingestion pipeline (4 PDFs + 8 CSVs) | ~30 seconds |
| ChromaDB embedding (33 chunks) | ~10 seconds |
| Routing (LLM call, `num_predict=20`) | 10–20 seconds |
| Synthesis (LLM call, `num_predict=500`) | 1–3 minutes |
| Tool calls (RAG + financial analysis) | <2 seconds |

---

## Extending to Real Data

The synthetic companies (NovaTech Solutions, Meridian Corp) can be replaced with real annual reports without any code changes:

1. Name PDF files as `Company_Name_YYYY.pdf` and CSV files as `Company_Name_YYYY_statement_type.csv`.
2. Upload via the Streamlit sidebar or the `/upload/pdf` and `/upload/csv` API endpoints.
3. The ingestion pipeline, chunker, embedder, and agent tools all operate generically on company/year metadata extracted from filenames.
