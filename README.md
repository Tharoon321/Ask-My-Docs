<p align="center">
  <h1 align="center">Ask My Docs</h1>
  <p align="center">
    <strong>Production-grade RAG system that lets you upload documents and ask questions — powered by Gemini, Qdrant, and Cohere.</strong>
  </p>
</p>

<p align="center">
  <a href="https://www.python.org/downloads/release/python-3110/"><img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python"></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
  <a href="https://react.dev"><img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white" alt="React"></a>
  <a href="https://vite.dev"><img src="https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white" alt="Vite"></a>
  <a href="https://qdrant.tech"><img src="https://img.shields.io/badge/Qdrant-Cloud-DC382D?logo=qdrant&logoColor=white" alt="Qdrant"></a>
  <a href="https://ai.google.dev"><img src="https://img.shields.io/badge/Gemini-2.5%20Flash-4285F4?logo=google&logoColor=white" alt="Gemini"></a>
  <a href="https://cohere.com"><img src="https://img.shields.io/badge/Cohere-Rerank%20v3-39594D?logo=cohere&logoColor=white" alt="Cohere"></a>
  <a href="https://www.heroku.com"><img src="https://img.shields.io/badge/Deployed-Heroku-430098?logo=heroku&logoColor=white" alt="Heroku"></a>
</p>

---

## Live Demo

| Service | URL |
| :--- | :--- |
| **Frontend** | [production-rag-frontend-32a79abeda00.herokuapp.com](https://production-rag-frontend-32a79abeda00.herokuapp.com) |
| **Backend API** | [production-rag-backend-ee68b0957f37.herokuapp.com](https://production-rag-backend-ee68b0957f37.herokuapp.com) |
| **API Docs (Swagger)** | [production-rag-backend-ee68b0957f37.herokuapp.com/docs](https://production-rag-backend-ee68b0957f37.herokuapp.com/docs) |

---

## What is Ask My Docs?

Ask My Docs is a full-stack Retrieval-Augmented Generation (RAG) application. Users upload text documents through a modern chat interface, and the system ingests, chunks, embeds, and indexes them. When a user asks a question, the backend retrieves the most relevant passages using a hybrid search strategy, reranks them with a cross-encoder, and generates a grounded answer with inline source citations.

Every answer is traceable — the system extracts and validates citations so users know exactly which document each claim comes from.

---

## Architecture

The system is split into two independently deployed services that communicate over HTTPS.

```mermaid
graph TB
    subgraph Frontend["Frontend — React + Vite"]
        UI["Chat Interface"]
        Upload["Document Upload"]
        Display["Answer + Citations Display"]
    end

    subgraph Backend["Backend — FastAPI"]
        subgraph Ingestion["Ingestion Pipeline"]
            Chunker["Chunker<br/>512 tokens, 50 overlap"]
            Embedder["Embedder<br/>Gemini Embedding 2"]
            Indexer["Indexer"]
        end

        subgraph Query["Query Pipeline"]
            BM25["BM25 Keyword Search"]
            Vector["Vector Similarity Search"]
            RRF["Reciprocal Rank Fusion"]
            Reranker["Reranker<br/>Cohere v3"]
            Generator["Generator<br/>Gemini 2.5 Flash"]
        end
    end

    subgraph Storage["External Services"]
        Qdrant["Qdrant Cloud<br/>Vector Database"]
        BM25Index["BM25 Index<br/>Pickled on Disk"]
    end

    UI -->|"POST /ask"| BM25
    UI -->|"POST /ask"| Vector
    Upload -->|"POST /ingest"| Chunker

    Chunker --> Embedder
    Embedder --> Indexer
    Indexer --> Qdrant
    Indexer --> BM25Index

    BM25 --> BM25Index
    Vector --> Qdrant
    BM25 --> RRF
    Vector --> RRF
    RRF --> Reranker
    Reranker --> Generator
    Generator --> Display
```

### How the Pipelines Work

**Ingestion** — When a user uploads documents:

1. Documents are split into overlapping chunks (512 tokens with 50-token overlap) to preserve context at boundaries.
2. Each chunk is embedded into a 3072-dimensional vector using Gemini Embedding 2.
3. Vectors are stored in Qdrant Cloud for semantic search, and a BM25 index is built for keyword search.

**Query** — When a user asks a question:

1. The question is sent to both BM25 (keyword match) and Qdrant (semantic similarity) in parallel.
2. Results from both retrievers are merged using Reciprocal Rank Fusion (k=60), which combines rankings without needing score normalization.
3. The top candidates are re-scored by Cohere's cross-encoder reranker for precision.
4. The highest-ranked passages are sent to Gemini 2.5 Flash with a grounded QA prompt.
5. The model generates an answer with inline citations like `[doc_001]`, which are validated by Pydantic before returning.

---

## Tech Stack

### Backend

| Layer            | Technology              | Purpose                                    |
|------------------|-------------------------|--------------------------------------------|
| Web Framework    | FastAPI + Uvicorn       | Async REST API with auto-generated docs    |
| Embeddings       | Gemini Embedding 2      | 3072-dim document and query embeddings     |
| Vector Database  | Qdrant Cloud            | Cosine similarity nearest-neighbor search  |
| Keyword Search   | BM25Okapi               | TF-IDF based lexical retrieval             |
| Rank Fusion      | Reciprocal Rank Fusion  | Merges keyword + semantic rankings (k=60)  |
| Reranking        | Cohere Rerank v3        | Cross-encoder relevance scoring            |
| Generation       | Gemini 2.5 Flash        | Grounded answer synthesis with citations   |
| Validation       | Pydantic v2             | Schema enforcement + citation integrity    |

### Frontend

| Layer            | Technology              | Purpose                                    |
|------------------|-------------------------|--------------------------------------------|
| Framework        | React 19                | Component-based UI                         |
| Build Tool       | Vite 7                  | Fast development and production builds     |
| HTTP Client      | Fetch API               | API communication                          |
| Animations       | Framer Motion           | Smooth transitions and micro-interactions  |
| Icons            | React Icons             | UI iconography                             |
| Styling          | Vanilla CSS             | Glassmorphism dark theme                   |

### Infrastructure

| Layer            | Technology              | Purpose                                    |
|------------------|-------------------------|--------------------------------------------|
| Containerization | Docker                  | Reproducible production builds             |
| CI/CD            | GitHub Actions          | Automated deploy on push to `main`         |
| Hosting          | Heroku                  | Container-based cloud hosting              |
| Frontend Server  | Nginx                   | Static asset serving in production         |

---

## Project Structure

### Backend — `Production-RAG-Backend`

```
├── src/
│   ├── api/
│   │   ├── main.py                 # App factory, CORS, health endpoints
│   │   └── routes.py               # /ask, /ingest, /debug/* handlers
│   ├── ingestion/
│   │   ├── chunker.py              # Token-based overlapping chunking
│   │   ├── embedder.py             # Gemini embedding generation
│   │   └── indexer.py              # Qdrant upsert + BM25 index builder
│   ├── retrieval/
│   │   ├── bm25_retriever.py       # BM25 keyword search
│   │   ├── vector_retriever.py     # Qdrant vector similarity search
│   │   └── hybrid.py               # Async parallel retrieval + RRF fusion
│   ├── reranking/
│   │   └── reranker.py             # Cohere cross-encoder reranking
│   └── generation/
│       ├── prompt_builder.py       # System + user prompt construction
│       ├── answer_model.py         # RAGResponse schema + citation validator
│       └── generator.py            # Gemini answer generation
├── tests/
│   ├── conftest.py                 # Shared fixtures with mocked services
│   ├── test_chunker.py             # Chunker unit tests
│   └── test_endpoints.py           # API integration tests
├── .github/workflows/deploy.yml    # CI/CD pipeline
├── Dockerfile                      # Production container
├── requirements.txt                # Pinned dependencies
└── pyproject.toml                  # Project metadata
```

### Frontend — `Production-RAG-Frontend`

```
├── src/
│   ├── pages/
│   │   └── Home.jsx                # Main chat interface page
│   ├── components/
│   │   ├── SearchBar.jsx           # Question input with animated submit
│   │   ├── UploadDocs.jsx          # Drag-and-drop document upload
│   │   ├── AnswerCard.jsx          # AI answer display with citations
│   │   └── SourceCard.jsx          # Citation source display
│   ├── main.jsx                    # React entry point
│   └── styles.css                  # Glassmorphism dark theme
├── .github/workflows/deploy.yml    # CI/CD pipeline
├── Dockerfile                      # Multi-stage build (Node → Nginx)
├── nginx.conf.template             # Production Nginx config
├── package.json                    # Dependencies
└── index.html                      # HTML entry point
```

---

## API Reference

### `POST /ask` — Ask a Question

```bash
curl -X POST https://production-rag-backend-ee68b0957f37.herokuapp.com/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is FastAPI?", "top_k": 5}'
```

**Response:**

```json
{
  "answer": "FastAPI is a modern, high-performance web framework for building APIs with Python. [doc_001]",
  "citations": ["doc_001"],
  "latency_ms": 1842.37
}
```

### `POST /ingest` — Upload Documents

```bash
curl -X POST https://production-rag-backend-ee68b0957f37.herokuapp.com/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "documents": [
      {
        "id": "doc_001",
        "text": "FastAPI is a modern web framework for building APIs with Python.",
        "metadata": {"source": "docs.txt"}
      }
    ]
  }'
```

**Response:**

```json
{
  "message": "Documents ingested successfully.",
  "documents": 1,
  "chunks": 1
}
```

### Other Endpoints

| Endpoint         | Method | Description                        |
|------------------|--------|------------------------------------|
| `/`              | GET    | API health message                 |
| `/health`        | GET    | Health check                       |
| `/debug/echo`    | POST   | Echo request headers and body      |
| `/debug/count`   | GET    | Qdrant vector count                |
| `/debug/genai`   | GET    | Test Gemini API connectivity       |
| `/debug/cohere`  | GET    | Test Cohere API connectivity       |
| `/debug/qdrant`  | GET    | Test Qdrant connectivity           |

---

## Getting Started

### Prerequisites

- Python 3.11+, Node.js 20+
- API keys: [Gemini](https://ai.google.dev), [Cohere](https://dashboard.cohere.com), [Qdrant Cloud](https://cloud.qdrant.io)

### Backend Setup

```bash
git clone https://github.com/Tharoon321/Production-RAG-Backend.git
cd Production-RAG-Backend

python -m venv venv
source venv/bin/activate    # macOS/Linux
venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

Create `.env`:

```env
GEMINI_API_KEY=your_gemini_key
CO_API_KEY=your_cohere_key
QDRANT_URL=https://your-cluster.cloud.qdrant.io:6333
QDRANT_API_KEY=your_qdrant_key
```

Run:

```bash
uvicorn src.api.main:app --reload --port 8000
```

### Frontend Setup

```bash
git clone https://github.com/Tharoon321/Production-RAG-Frontend.git
cd Production-RAG-Frontend

npm install
```

Create `.env`:

```env
VITE_API_URL=http://localhost:8000
```

Run:

```bash
npm run dev
```

---

## Deployment

Both services deploy automatically to Heroku via Docker containers when code is pushed to `main`.

### CI/CD Pipeline

```
Push to main → GitHub Actions → Build Docker Image → Push to Heroku Container Registry → Release
```

### Required GitHub Secrets (per repo)

| Secret            | Value                          |
|-------------------|--------------------------------|
| `HEROKU_API_KEY`  | Output of `heroku auth:token`  |
| `HEROKU_APP_NAME` | Your Heroku app name           |

The frontend Dockerfile uses a multi-stage build: Node.js builds the static assets, then Nginx serves them. The backend Dockerfile runs Uvicorn with Heroku's dynamic `$PORT`.

---

## Testing

```bash
cd Production-RAG-Backend
pytest tests/ -v
```

All external services are mocked — no API keys or network access required to run tests.

---

<p align="center">
  Built by <a href="https://github.com/Tharoon321">Tharoon</a>
</p>
