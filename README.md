# Personal Learning and Skill-Gap Analysis Agent

An end-to-end learning and skill-gap analysis platform built with **FastAPI**, **Streamlit**, **Hybrid RAG (BM25 + ChromaDB)**, **Groq Whisper Speech-to-Text**, and **LLM API-based rubric evaluation**.

**Project Type:** Internship Project  
**Team:** Prateek Goswami and Shorya Prajapat

---

## Features

- **Document Upload & Indexing**
  - Upload course materials (PDF, DOCX, PPTX, TXT, MD) from the Admin Portal into ChromaDB + BM25.
  - Upload candidate **Resume** and target **Job Description (JD)** for personalized interviews and diagnostics.
  - Automatic UTF-8 sanitization prevents tokenizer crashes on mathematical symbols in PDFs.
- **Hybrid RAG Q&A**
  - Combines **BM25** lexical search with **sentence-transformers** (`all-MiniLM-L6-v2`) dense vectors stored in **ChromaDB** via **Reciprocal Rank Fusion (RRF)**.
  - Uses **Groq LLM API** with automatic fallback to **Hugging Face Serverless Inference API**.
- **Adaptive AI Audio Mock Interviews**
  - Transcribes spoken answers via **Groq Whisper** (`whisper-large-v3-turbo`) with WPM and filler-word fluency metrics.
  - Evaluates answers directly via the **Groq LLM API** across 6 weighted rubric dimensions (`technical_correctness`, `conceptual_understanding`, `relevance`, `completeness`, `clarity`, `communication`).
  - Generates contextual follow-ups and detailed end-of-session reports.
- **Timed MCQ Examination Battery**
  - Generates role-calibrated multiple-choice questions with live timers and explanations.
- **Curated Question Bank (2,200 Questions)**
  - Covers 11 core CS & AI/ML topics with search, filters, topic browsing, bookmarks, and JSON/CSV import.
- **ATS Resume Analysis & Diagnostics**
  - Deterministic resume-vs-JD keyword matching, section audit, action-verb checks, and improvement suggestions.
- **Simple Email + Password Authentication**
  - bcrypt password hashing with SQLite-backed session tokens (supports both user and admin login).

---

## Project Structure

The frontend and backend are cleanly separated:

```text
.
├── backend/
│   ├── .env.example          # Environment variable template (copy to backend/.env)
│   ├── requirements.txt      # FastAPI, RAG, ML/NLP, Whisper & testing dependencies
│   ├── data/
│   │   ├── question_bank/    # Curated 2,200-question JSON bank
│   │   ├── raw_documents/    # Uploaded documents (gitignored)
│   │   ├── processed_chunks/ # Cached chunks (gitignored)
│   │   ├── vector_store/     # ChromaDB persistence (gitignored)
│   │   └── audio_recordings/ # Retained audio clips (gitignored)
│   ├── evaluation/           # RAGAS & TruLens evaluation scripts
│   ├── models/               # Reserved directory (.gitkeep)
│   ├── scripts/              # Question bank builder & seed batches
│   ├── src/
│   │   ├── api/              # FastAPI app & route modules
│   │   ├── auth/             # Session management & auth dependencies
│   │   ├── document_intelligence/ # Multi-format parser & chunker
│   │   ├── interviewer/      # Audio interviewer, STT, MCQ & question bank services
│   │   ├── ml_scoring/       # Deterministic ATS resume scorer
│   │   ├── rag_assistant/    # Embeddings, hybrid retriever & LLM generator
│   │   └── utils/            # SQLite persistence, logger & text sanitization
│   └── tests/                # Pytest suite
├── frontend/
│   ├── app.py                # Streamlit entry point & navigation
│   ├── requirements.txt      # Lightweight UI-only dependencies
│   ├── text_utils.py         # Standalone HTML sanitization helper
│   ├── theme.py              # Editorial design system & reusable components
│   └── views/                # Login, Upload, Chat, Interview, Question Bank, Diagnostics, Admin
├── EXPLANATION.md            # Detailed technical implementation guide
└── project.tex               # LaTeX internship report
```

---

## Quick Start (Local Development with `.venv`)

### 1. Clone the Repository
```bash
git clone https://github.com/Shorya1117/CLE-Project-.git
cd CLE-Project-
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python3.13 -m venv .venv
source .venv/bin/activate      # On Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt -r frontend/requirements.txt
```

### 3. Configure Environment Variables
Copy the template into `backend/.env` and fill in your API keys and admin credentials:
```bash
cp backend/.env.example backend/.env
```

Key variables in `backend/.env`:
| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | Required for Groq LLM evaluation, Q&A, and Whisper STT |
| `HF_API_TOKEN` | Optional Hugging Face fallback token |
| `ADMIN_EMAIL` | Admin login email (default: `admin@jklu.edu.in`) |
| `ADMIN_PASSWORD` | Strong password for the Admin Portal |
| `SQLITE_DB_PATH` | Path to SQLite database (e.g., `./data/learning_agent.db`) |
| `CHROMA_PERSIST_DIR` | Path to ChromaDB directory (e.g., `./data/vector_store/chroma`) |
| `QUESTION_BANK_PATH` | Path to `questions.json` (`./data/question_bank/questions.json`) |

*(Never commit `backend/.env` — it is already ignored by `.gitignore`.)*

### 4. Start the Backend (Terminal 1)
```bash
cd backend
../.venv/bin/uvicorn src.api.main:app --reload --port 8000
```
- API root: `http://127.0.0.1:8000`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### 5. Start the Frontend (Terminal 2)
```bash
cd frontend
../.venv/bin/streamlit run app.py
```
- UI: `http://localhost:8501`
- Set `API_BASE_URL` if your backend runs on a different host/URL (defaults to `http://127.0.0.1:8000`).

---

## Admin Login

Use the **same Sign In page** with the `ADMIN_EMAIL` and `ADMIN_PASSWORD` configured in `backend/.env`. You will be routed automatically to the **Admin Portal**, where you can upload/manage course materials, inspect users and assessment results, and sync the question bank.

---

## Running Tests

From `backend/`:
```bash
cd backend
../.venv/bin/python -m pytest -v
```

---

## Deployment Notes

- **Backend:** Deploy `backend/` on a host with **at least 2 GB RAM** and a **persistent volume** (e.g., Hugging Face Spaces Docker, Railway, Render Starter+, or a VPS with Docker Compose). Point `SQLITE_DB_PATH`, `CHROMA_PERSIST_DIR`, and `AUDIO_STORAGE_DIR` to the persistent disk rather than `/tmp`.
- **Frontend:** Deploy `frontend/` on **Streamlit Community Cloud** (main file path: `frontend/app.py`) and set `API_BASE_URL` to your deployed backend URL.
- **Security:** Restrict `allow_origins` in `backend/src/api/main.py` to your frontend domain and replace the static admin token with a signed/stored session token before public exposure.
