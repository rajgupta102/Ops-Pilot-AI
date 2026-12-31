# OpsPilot AI — Business Operations Intelligence Platform

OpsPilot AI is a portfolio project scaffold for bringing business data analysis, document Q&A, and human-reviewed reporting into one workspace.

## Current implementation
- FastAPI service with a health endpoint.
- CSV upload and exploratory summaries (row/column counts, missing values, numeric statistics, and column names).
- Document ingestion and retrieval using ChromaDB with OpenAI embeddings.
- Context-grounded document answers using the OpenAI API.
- React/Vite dashboard for uploading CSV files and viewing analysis results.
- An example n8n workflow for a human-approval reporting process.

## Architecture
```text
React + Vite
    |
    v
FastAPI API
    |-- CSV analytics (Pandas)
    |-- Document retrieval (ChromaDB)
    |-- Answer generation (OpenAI API)
    |
    +-- PostgreSQL (planned persistence layer)
    +-- LangGraph agent orchestration (extension point)
    +-- n8n (optional workflow automation)
```

## Project structure
```text
backend/
  app/main.py
  requirements.txt
frontend/
  src/App.jsx
  src/main.jsx
  index.html
  package.json
n8n/
  human_approval_workflow.json
.env.example
.gitignore
```

## Run locally

### 1. Backend
Use Python 3.10+.

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` in the repository root and add your OpenAI API key if you want to use document Q&A.

Start the API from the `backend` directory:

```bash
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

### 2. Frontend
In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite. The frontend expects the API at `http://127.0.0.1:8000`.

## API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API health check |
| POST | `/analytics/csv` | Upload a CSV and receive a data profile |
| POST | `/documents/ingest` | Index a text/Markdown document |
| POST | `/documents/ask` | Retrieve relevant chunks and generate an answer |

## Environment variables
- `OPENAI_API_KEY`: required for document embeddings and answer generation.
- `CHROMA_PATH`: local ChromaDB persistence directory (defaults to `./chroma_data`).
- `OPENAI_CHAT_MODEL`: chat model name (defaults to `gpt-4o-mini`).

## Notes and next steps
This repository is an initial working foundation, not a claim that every planned enterprise feature is complete. PostgreSQL persistence, authentication, a LangGraph multi-tool agent, and production n8n deployment are extension tasks. The included n8n JSON is a starter workflow template and needs credentials plus endpoint configuration before activation.

## Tech stack
Python, FastAPI, Pandas, ChromaDB, OpenAI API, React, Vite, JavaScript, n8n, Git, and GitHub.

## License
MIT
