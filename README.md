# DesignMate AI — RAG-Powered UI/UX Design Assistant

DesignMate AI is a responsive workspace for organizing UX projects and creating structured product briefs, persona hypotheses, user flows, and text-based usability/accessibility reviews. Its knowledge assistant uses semantic retrieval over curated UX and accessibility references and can ask a configured backend LLM to generate evidence-grounded answers.

**CampusConnect** is seeded as clearly labeled sample content for a college community app. It is a demonstration project, not a real customer or research finding.

## Features

- Responsive dashboard, projects, project workspaces, design tools, knowledge assistant, and AI configuration status.
- SQLite persistence for projects and saved design outputs.
- Four typed, validated generation workflows; successful results are saved automatically and can be associated with projects.
- Persona results are explicitly identified as AI-generated hypotheses requiring validation.
- Accessibility reviews analyze text supplied by the user; screenshot/image analysis is not implemented.
- Semantic RAG over Markdown, UTF-8 text, and text-based PDF documents, with source title, section, URL, retrieval date, and excerpts.
- Explicit messages for missing LLM configuration, unavailable RAG dependencies, empty retrieval, and insufficient evidence. No mock responses are presented as real AI output.

## Architecture

```text
React + Vite + React Router
        │ same-origin /api and /health development proxy
        ▼
FastAPI + Pydantic ─────── backend-only OpenAI-compatible LLM provider
        │
        ├── SQLAlchemy ─── SQLite projects and design outputs
        └── RAG services
              ├── Markdown / text / PDF parsing and section-aware chunking
              ├── Sentence Transformers embeddings
              └── Persistent ChromaDB vector collection
```

The knowledge pipeline has distinct stages:

1. **Embedding generation:** indexing parses source files, splits them into overlapping chunks, and stores their Sentence Transformers vectors and source metadata in ChromaDB.
2. **Retrieval:** for a question, the embedding model creates a query vector and ChromaDB returns semantically similar chunks. The assistant cites only evidence actually returned by retrieval.
3. **Answer generation:** when configured, the backend sends the question and retrieved evidence to the LLM. The LLM API key is read only by the backend. With no relevant evidence the assistant returns an insufficient-evidence message without calling the LLM.

## Folder structure

```text
DesignMateAI/
├── backend/
│   ├── app/
│   │   ├── api/                 # FastAPI routes
│   │   ├── models/              # SQLAlchemy models
│   │   ├── rag/                 # Ingestion, chunking, vector retrieval
│   │   ├── services/            # LLM and workflow logic
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── schemas.py
│   │   └── main.py
│   ├── data/
│   │   ├── knowledge/           # Curated Markdown source documents
│   │   ├── chroma/              # Generated vector store (ignored)
│   │   └── designmate.db        # Generated SQLite database (ignored)
│   ├── tests/
│   ├── requirements.txt
│   └── requirements-rag.txt
├── frontend/
│   ├── src/api/                 # Central API client
│   ├── src/components/           # Shared layout and UI components
│   ├── src/pages/                # Dashboard, projects, tools, assistant
│   ├── src/styles.css
│   └── package.json
├── .env.example                 # Placeholder configuration only
├── .gitignore
└── README.md
```

## Requirements and environment configuration

- Windows 10/11
- Python 3.10 or newer with the Python launcher (`py`)
- Node.js 18 or newer and npm
- Optional for semantic knowledge indexing: Sentence Transformers, ChromaDB, and pypdf (installed from `backend/requirements-rag.txt`)
- Optional for generated workflow and knowledge answers: an OpenAI-compatible provider API key

Copy `.env.example` to the project-root `.env` and edit it as needed:

| Variable | Purpose |
| --- | --- |
| `FRONTEND_ORIGIN` | Allowed browser origin for FastAPI CORS (default `http://localhost:5173`). |
| `DATABASE_URL` | SQLAlchemy database URL; defaults to the project SQLite database. |
| `LLM_API_KEY` | Provider credential used by the backend only; blank disables LLM generation. |
| `LLM_MODEL` | Provider model name. |
| `LLM_BASE_URL` | OpenAI-compatible API base URL. |
| `CHROMA_PERSIST_DIRECTORY` | Persistent local ChromaDB data directory. |
| `RAG_COLLECTION_NAME` | ChromaDB collection used for UX knowledge. |
| `EMBEDDING_MODEL` | Sentence Transformers model used for both indexing and query embedding. |
| `RAG_CHUNK_SIZE` / `RAG_CHUNK_OVERLAP` | Chunking size and overlap. |
| `RAG_TOP_K` / `RAG_MAX_DISTANCE` | Retrieval count and maximum accepted cosine distance. |

Keep the real `.env` file and credentials out of source control. Do not add LLM keys to frontend files, `VITE_*` variables, or browser requests. The repository has no Git metadata in this workspace, so tracked/committed-file status cannot be independently audited here; `.gitignore` excludes `.env`, virtual environments, `node_modules`, frontend build output, SQLite runtime files, and generated ChromaDB files.

## Install and run (Windows PowerShell)

The backend environment and frontend packages are installed in `backend\.venv` and `frontend\node_modules`. **Do not recreate the environment or reinstall packages for normal startup.** If setting up a fresh checkout, install once:

```powershell
Set-Location C:\Users\valli\DesignMateAI
py -3 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm install
```

Only if you need semantic knowledge indexing, install the optional RAG requirements once:

```powershell
Set-Location C:\Users\valli\DesignMateAI
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-rag.txt
```

Open **two separate PowerShell terminals** at `C:\Users\valli\DesignMateAI`.

### Terminal 1 — backend

```powershell
Set-Location C:\Users\valli\DesignMateAI
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Run Uvicorn from the project root so the default relative SQLite URL resolves to `backend\data\designmate.db`. The API starts at `http://127.0.0.1:8000`; health is at `http://127.0.0.1:8000/health`, and interactive API docs are at `http://127.0.0.1:8000/docs`.

No LLM key is required to start the application or use projects, saved outputs, and other non-AI features. Without `LLM_API_KEY`, AI generator and answer requests display a clear configuration message; the application does not substitute fabricated AI output. To enable actual LLM generation, create the project-root `.env` from `.env.example`, add the provider key and configuration there, then restart Uvicorn.

### Terminal 2 — frontend

```powershell
Set-Location C:\Users\valli\DesignMateAI\frontend
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). Vite proxies `/api` and `/health` to the backend at port 8000. Run `npm install` only if this checkout does not have `frontend\node_modules`.

## RAG setup and ingestion

This current workspace's `backend\data\chroma\` index contains 38 chunks from the 8 starter sources; generated vector files are ignored and may not exist in a fresh checkout. **Do not run ingestion just to start the app.** Re-index only when source documents have changed or when setting up a fresh/empty index. Before indexing, check `/api/status` or the Knowledge Assistant page; a nonzero indexed-chunk count means an index already exists.

When re-indexing is needed, run this from the project root. The module command intentionally runs with `backend` as the current directory so Python resolves `app.rag.ingest`; it uses the already-installed backend environment:

```powershell
Set-Location C:\Users\valli\DesignMateAI\backend
..\.venv\Scripts\python.exe -m app.rag.ingest
```

Re-indexing can load the configured embedding model and may need network access if the model is not already cached; it is not part of application startup. Changing `EMBEDDING_MODEL` requires re-indexing all sources. The default vector database is `backend\data\chroma\`; it is generated runtime data and should not be committed. Text-based PDFs are supported; scanned/image PDFs require OCR before ingestion. Individual knowledge files are limited to 10 MiB.

## API routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | API health and version. |
| `GET` / `POST` | `/api/projects` | List or create projects. |
| `GET` / `PUT` / `DELETE` | `/api/projects/{project_id}` | Open, update, or delete a project. |
| `GET` / `POST` | `/api/design-outputs` | Retrieve or save design outputs; list can be filtered by `project_id`. |
| `POST` | `/api/generate/brief` | Generate a structured product brief. |
| `POST` | `/api/generate/persona` | Generate an explicitly hypothetical persona. |
| `POST` | `/api/generate/flow` | Generate user steps, decision points, alternatives, and recovery states. |
| `POST` | `/api/generate/review` | Generate text-based usability/accessibility findings. |
| `POST` | `/api/knowledge/query` | Retrieve relevant knowledge and generate an evidence-grounded answer with citations. |
| `GET` | `/api/knowledge/sources` | List indexed source metadata and chunk counts. |
| `POST` | `/api/knowledge/reindex` | Re-index the curated source directory. |
| `GET` | `/api/status` | Report LLM/RAG readiness without returning credentials. |
| `POST` | `/api/assistant` | General assistant response when an LLM key is configured. |

## Tests and production build

From the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
npm --prefix frontend run build
```

The backend tests cover API validation and persistence, all four workflow response paths with test doubles, empty-index and missing-key behavior, source/citation metadata, chunking, and Chroma nearest-neighbor retrieval using deterministic **test-only** embeddings. They do not prove that a live third-party LLM or a downloaded production embedding model is configured.

## Troubleshooting

- **Frontend reports it cannot reach DesignMate:** make sure Uvicorn is running on port 8000 and Vite is using port 5173. If Vite selects another port, update `FRONTEND_ORIGIN` in `.env` to that origin and restart the backend.
- **`/health` works but AI generation returns 503:** set `LLM_API_KEY` in the project-root `.env`, confirm the provider base URL/model, and restart the backend. The key is intentionally not configured in the frontend.
- **Knowledge status says dependencies are missing:** activate the backend environment and run `python -m pip install -r backend\requirements-rag.txt`.
- **Knowledge index is empty:** from the project root, run the RAG ingestion commands above. Confirm `backend/data/knowledge/` contains supported documents and inspect the ingestion summary.
- **Embedding model download or load fails:** check network access, disk space, the `EMBEDDING_MODEL` value, and whether the selected model is available to Sentence Transformers. Re-index after resolving the issue.
- **Port 8000 or 5173 is already in use:** stop the existing development server or select a free port; if the frontend port changes, update `FRONTEND_ORIGIN` accordingly.
- **Generated output is missing from a project:** select that project in the generator before submitting. Successful generator responses are saved automatically; direct `/api/design-outputs` saves are also supported.
- **Project data appears reset:** verify `DATABASE_URL` points to the intended SQLite file. The default `backend/data/designmate.db` persists between runs.
