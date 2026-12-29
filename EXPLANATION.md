# EXPLANATION.md — Technical Implementation Guide

## Personal Learning and Skill-Gap Analysis Agent

**Project Type:** Internship Project | **Team:** Prateek Goswami and Shorya Prajapat

---

## 1. What This Project Is

This project is an **end-to-end learning and skill-gap analysis platform** that helps students and candidates:
1. Upload course materials (textbooks, syllabi, lecture notes, exam papers) as well as their Resume and target Job Description (JD)
2. Ask questions answered directly from uploaded materials using **Hybrid RAG** (Retrieval-Augmented Generation)
3. Take **adaptive AI audio mock interviews** (Whisper speech-to-text + LLM evaluation) and **timed MCQ mock interviews** aligned with their resume and target role
4. Browse and bookmark a curated **2,200-question bank** across 11 core topics
5. Receive **ATS resume scoring**, topic-level diagnostics, and performance dashboards

---

## 2. Architecture Decisions & Rationale

### Separated `frontend/` and `backend/`
The project is split into two independent folders so the lightweight UI and heavier API/RAG backend can run and deploy separately:
- **`frontend/`**: Standalone Streamlit app (`app.py`, `theme.py`, `text_utils.py`, `views/`, `requirements.txt`) with zero imports from `backend/`. Communicates solely over HTTP (`API_BASE_URL`).
- **`backend/`**: FastAPI server (`src/`, `data/`, `models/`, `scripts/`, `evaluation/`, `tests/`, `.env`, `requirements.txt`).

### Why Hybrid Retrieval (BM25 + Dense Vectors)?
Neither sparse nor dense retrieval alone is sufficient for technical content:
- **BM25 handles exact matches**: Technical terms like `"Dijkstra"`, `"PCA"`, `"ACID"`, `"GIL"` need exact keyword matching.
- **Dense vectors handle semantic meaning**: Questions phrased differently from notes (e.g., *"What is dimensionality reduction?"* vs *"PCA reduces feature dimensions"*) need semantic similarity.
- **Reciprocal Rank Fusion (RRF)** merges both result lists (40% BM25, 60% Dense).

### Why API-Based LLM Evaluation (Instead of a Trained ML Model)?
- **No synthetic training bias**: Earlier prototypes explored a local Random Forest + XGBoost regressor trained on synthetic features (`scoring_model.joblib`). It has been replaced by **LLM API-based rubric evaluation** via **Groq** (with Hugging Face Serverless API fallback).
- **Richer feedback**: The API evaluates spoken transcripts across 6 weighted rubric dimensions (`technical_correctness`, `conceptual_understanding`, `relevance`, `completeness`, `clarity`, `communication`), identifies missing/incorrect concepts, and generates contextual follow-up questions.
- **Simpler deployment**: No trained model files to version, maintain, or retrain.

### Why ChromaDB & SQLite?
- **ChromaDB**: Persistent vector storage on disk with cosine similarity and metadata filtering.
- **SQLite**: Zero-configuration persistence for users, sessions, uploaded documents, question bank, MCQ results, and audio interview sessions/turns.

---

## 3. Module-by-Module Implementation Details

### Module 1: Document Intelligence (`backend/src/document_intelligence/`)

**`parser.py`** — Multi-format document parser
- Supports PDF (`PyPDF2`), DOCX (`python-docx`), PPTX (`python-pptx`), TXT, and MD.
- Includes **UTF-8 sanitization** (`_sanitize_utf8()`) to strip lone UTF-16 surrogates (common in math symbols extracted from ML textbooks) and null bytes before chunking/embedding.

**`chunker.py`** — Structure-aware text splitter
- Splits documents into heading-aware / slide-aware chunks (512-word size, 64-word overlap) tagged with source metadata.

### Module 2: RAG Assistant (`backend/src/rag_assistant/`)

**`embeddings.py`** — Local embedding engine
- Uses `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional, L2-normalized, CPU-friendly).
- Sanitizes text with `_clean_text()` before encoding to prevent tokenizer encoding crashes.

**`hybrid_retriever.py`** — Core search engine
- Combines **BM25Okapi** (in-memory, rebuilt from ChromaDB on startup) with **ChromaDB** persistent dense vectors via weighted RRF (`k=60`).

**`generator.py`** — LLM response generation
- Calls the **Groq API** (primary + fallback models) with fallback to **Hugging Face Inference API** (`Mistral-7B-Instruct`, `Zephyr-7B-beta`).

### Module 3: AI Interviewer & Question Bank (`backend/src/interviewer/`)

**`audio_interviewer.py`** — Adaptive AI audio interview engine
- Uses **Groq LLM API** to score spoken transcripts across 6 configurable rubric dimensions summing to 0–100.
- Dynamically decides `FOLLOW_UP`, `NEXT_QUESTION`, or `END_INTERVIEW` (up to 2 follow-ups per main question).
- Validates LLM JSON outputs with Pydantic and retries up to 3 times before falling back to a heuristic score.

**`audio_service.py`** — Speech-to-text & fluency metrics
- Validates/stores uploaded audio with retention cleanup, transcribes via **Groq Whisper** (`whisper-large-v3-turbo`), and computes deterministic fluency metrics (WPM and filler-word counts).

**`mcq_generator.py`** — Timed MCQ examination battery calibrated to uploaded Resume + JD.

**`role_matcher.py`** — Skill taxonomy and Resume-vs-JD skill-gap analysis.

**`ingestion.py` & `scraper_pipeline.py`** — Curated question bank pipeline
- Seeds **2,200 questions** across 11 topics from `backend/data/question_bank/questions.json`.
- Uses fast O(N) exact SHA-256 fingerprint deduplication for curated bank seeding (`enable_lexical_dedup=False`, `enable_semantic_dedup=False`), while regular ingestion supports exact, lexical (`SequenceMatcher`), and semantic dedup.

### Module 4: ATS Resume Analysis (`backend/src/ml_scoring/`)

**`ats_scorer.py`** — Deterministic ATS resume scorer
- Computes resume-vs-JD compatibility using keyword categories, recommended resume sections, action verbs, and quantification checks — no trained ML model required.

---

## 4. Authentication & API Layer (`backend/src/api/` & `backend/src/auth/`)

Simple **email + password authentication** (bcrypt password hashing + SQLite-backed session tokens — no OTP verification):

| Endpoint Group | Purpose |
|----------------|---------|
| `/api/v1/auth/*` | Signup, Signin (student & admin), Logout, `/auth/me` |
| `/api/v1/admin/*` | Admin course material upload/delete, users, MCQ & audio results |
| `/api/v1/upload/*` | Upload Resume & Job Description |
| `/api/v1/ask` | Hybrid RAG Q&A over uploaded materials |
| `/api/v1/mcq/*` | Timed MCQ mock interview sessions & scoring |
| `/api/v1/audio-interview/*` | Adaptive AI audio interview sessions, Whisper STT, reports |
| `/api/v1/questions/*` | Search, filter, bookmark, and import into the 2,200-question bank |
| `/api/v1/scraping/*` | Question bank stats & re-seeding |
| `/api/v1/score/ats/analyze` | ATS resume compatibility & suggestions |
| `/health` | Component health check |

---

## 5. Frontend Layer (`frontend/`)

Standalone Streamlit app with:
1. **Login / Register** — Email + password authentication (routes admins automatically to the Admin Portal)
2. **01 — Upload Documents** — Resume and Job Description upload
3. **02 — Curriculum Q&A** — RAG-grounded Q&A chat with source citations
4. **03 — Mock Interview** — Adaptive AI Audio Interview & Timed MCQ Battery
5. **04 — Question Bank** — Search, filter, browse by topic, bookmark, and import
6. **05 — Diagnostics** — ATS resume audit, MCQ & audio interview charts/reports
7. **Admin Portal** — Course material indexing, users, assessment results, and question bank sync

---

## 6. Evaluation & Reliability (`backend/evaluation/`)

- **`eval_ragas.py`** & **`eval_trulens.py`** for RAG faithfulness, relevance, and groundedness checks.
- **SQLite state persistence** for interview progress, sessions, and results.
- **Multi-model API fallback** (Groq primary → Groq fallback → Hugging Face API).
- **UTF-8 sanitization** on both document ingestion and embedding generation.

---

## 7. How to Run

### Setup Virtual Environment (project root)
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r frontend/requirements.txt
```

### Start Backend (`backend/.env` is preconfigured)
```bash
cd backend
../.venv/bin/uvicorn src.api.main:app --reload --port 8000
```

### Start Frontend (new terminal)
```bash
cd frontend
../.venv/bin/streamlit run app.py
```

### Run Tests
```bash
cd backend
../.venv/bin/python -m pytest -v
```
