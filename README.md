# Ask My Docs

Upload documents, ask questions in plain English, and get short answers that link to the exact passages they came from.

This is a full-stack Retrieval-Augmented Generation (RAG) app: a FastAPI backend and a React frontend, shipped as one Docker container.

![Ask My Docs answering a question and showing the passage it used](docs/screenshot.jpg)

## How it works

```mermaid
flowchart LR
    subgraph Upload
        D[Document] --> C[Split into chunks] --> E[Embed with Gemini] --> Q[(Qdrant)]
    end
    subgraph Ask
        U[Question] --> K[Keyword search: BM25]
        U --> V[Vector search: Qdrant]
        K --> F[Merge rankings: RRF]
        V --> F
        F --> R[Rerank: Cohere] --> G[Write answer: Gemini] --> X[Check citations]
    end
    Q -.-> K
    Q -.-> V
```

**Upload**

1. The text is split into 200-word chunks. Neighbours share 40 words, so a sentence on a boundary stays complete in at least one chunk.
2. Gemini turns each chunk into a 768-number vector that captures its meaning.
3. The vectors and the original text are stored in Qdrant. Uploading a file with the same name replaces the old version.

**Ask**

1. Two searches run. BM25 finds exact words, such as an error code. Vector search finds similar meaning, so "time off for adoption" matches "parental leave".
2. Reciprocal Rank Fusion merges both lists by position, because their scores are on different scales.
3. A Cohere cross-encoder reads the question with each candidate and keeps the best five chunks.
4. Gemini answers using only those chunks and cites them as `[1]`, `[2]`.
5. The backend removes any citation to a source that doesn't exist and returns the passages that were cited.

## Code map

| File | Job |
| --- | --- |
| `backend/app/main.py` | API routes, input limits, error handling, serves the React build |
| `backend/app/config.py` | Settings and API clients |
| `backend/app/chunking.py` | Splits documents into overlapping chunks |
| `backend/app/store.py` | Embeddings, saving to Qdrant, vector search |
| `backend/app/retrieval.py` | BM25, rank fusion, reranking |
| `backend/app/generation.py` | Prompt, answer, citation check |
| `frontend/src/` | Upload panel, chat, and one file for API calls |

## Design decisions

- **Qdrant is the only place data is stored.** The BM25 index is held in memory and rebuilt from Qdrant, so a restart loses nothing when Qdrant Cloud is used.
- **Reranking is optional at runtime.** If Cohere fails, the app logs it and uses the fused order.
- **One container.** FastAPI serves the frontend, so there is one URL, one deployment, and no CORS setup.
- **Endpoints use `def`, not `async def`.** The SDK calls block, so FastAPI runs them in a thread pool and other requests keep moving.

## Limits

- There are no user accounts. Everyone who opens an instance shares the same documents.
- The BM25 index lives in one process, so running several servers would need a shared index, such as Qdrant sparse vectors.
- Only text and Markdown files are supported, up to 200,000 characters each.
- The citation check proves that a cited source exists, not that it supports the sentence.

## Run it locally

You need Python 3.12, Node.js 24, and free API keys for [Gemini](https://aistudio.google.com/apikey) and [Cohere](https://dashboard.cohere.com/api-keys).

```bash
cd frontend
npm install
npm run build

cd ../backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env          # macOS/Linux: cp; then add your keys
uvicorn app.main:app --reload
```

Open http://localhost:8000. API docs are at http://localhost:8000/docs.

Without a `QDRANT_URL`, Qdrant runs in memory and documents are lost on restart. For frontend work, run `npm run dev` in `frontend` while the backend is running.

## Test

```bash
cd backend
pytest
```

The tests run the real API with an in-memory Qdrant. Gemini and Cohere are replaced with fakes, so no keys are needed.

## Deploy for free

1. Create a free cluster at [Qdrant Cloud](https://cloud.qdrant.io) and copy its URL and API key.
2. In [Render](https://dashboard.render.com), choose **New > Blueprint** and select this repository. Render reads `render.yaml`.
3. Enter the four keys when asked.

Free tiers have two catches: Render sleeps after 15 idle minutes, so the first visit takes about a minute, and Qdrant suspends a free cluster after a week without use.
