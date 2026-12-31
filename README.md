# Ask My Docs

Upload documents, ask questions in plain English, and get short answers that link to the exact passages they came from.

This is a full-stack Retrieval-Augmented Generation (RAG) app: a FastAPI backend and a React frontend, shipped as one Docker container. Each user logs in and sees only their own documents.

![Ask My Docs answering a question and showing the passage it used](docs/screenshot.jpg)

## How it works

```mermaid
flowchart LR
    subgraph Upload
        D[Document] --> C[Split into chunks] --> E[Embed with Gemini] --> Q[(Postgres + pgvector)]
    end
    subgraph Ask
        U[Question] --> K[Keyword search: BM25]
        U --> V[Vector search: pgvector]
        K --> F[Merge rankings: RRF]
        V --> F
        F --> R[Rerank: Cohere] --> G[Write answer: Gemini] --> X[Check citations]
    end
    Q -.-> K
    Q -.-> V
```

**Upload**

1. The browser reads the text out of the file, including PDF and Word files, and sends only the text.
2. The text is split into 200-word chunks. Neighbours share 40 words, so a sentence on a boundary stays complete in at least one chunk.
3. Gemini turns each chunk into a 768-number vector that captures its meaning.
4. The vectors and the original text are stored in the database. Uploading a file with the same name replaces the old version.

**Ask**

1. Two searches run. BM25 finds exact words, such as an error code. Vector search finds similar meaning, so "time off for adoption" matches "parental leave".
2. Reciprocal Rank Fusion merges both lists by position, because their scores are on different scales.
3. A Cohere cross-encoder reads the question with each candidate and keeps the best five chunks.
4. Gemini answers using only those chunks and cites them as `[1]`, `[2]`.
5. The backend removes any citation to a source that doesn't exist and returns the passages that were cited.

## Project structure

```text
backend/
  app/
    main.py        Builds the app: routes, error handlers, React files
    api/           HTTP only: endpoints, security checks, schemas, error responses
    services/      What the app does: accounts, limits, documents, questions
    rag/           The pipeline, one file per stage
    core/          Settings, API clients, SQL database, password hashing
  tests/
    unit/          One function at a time
    integration/   Upload and ask through the real API
frontend/src/
  api/             Every call to the backend
  files/           Read the text out of a PDF, Word, text or Markdown file
  hooks/           State and logic: account, documents, chat, motion
  pages/           Login and workspace
  components/      Parts of a page
  scene/           The 3D scene behind both pages
docs/              Architecture and security notes
```

Requests move in one direction: `api` calls `services`, which calls `rag`. [docs/architecture.md](docs/architecture.md) follows an upload and a question through the code file by file.

## Design decisions

- **One database for accounts and vectors.** Accounts already needed SQL, and pgvector adds vector search to Postgres, so there is no second service to run. A user's old document is replaced in one transaction: a failed upload changes nothing. Locally the same code runs on SQLite, with cosine distance added as a Python function.
- **Vector search is exact, without an index.** Each user has at most 10 documents, so comparing the question with all of their chunks is fast and never misses the best match. With far more text per user, the next step is a pgvector HNSW index.
- **Sessions are stored on the server, not in a JWT.** Logging out ends the session immediately, and a leaked table can't be used to log in.
- **The database is the only place document text is stored.** The BM25 index is held in memory and rebuilt from the database, so a restart loses nothing.
- **Reranking is optional at runtime.** If Cohere fails, the app logs it and uses the fused order.
- **One container.** FastAPI serves the frontend, so there is one URL, one deployment, and no CORS setup.
- **PDF and Word files are read in the browser.** Parsing untrusted files is a common source of attacks and uses a lot of memory. A harmful file only meets the browser's sandbox, never the server. Each reader loads only when someone picks that kind of file.
- **Endpoints use `def`, not `async def`.** The SDK calls block, so FastAPI runs them in a thread pool and other requests keep moving.
- **The 3D scene shows what the app does.** Pages split into chunks when they are uploaded or searched, and the page an answer cites is turned to the front and highlighted. It loads after the page is usable, follows the device's reduced-motion setting, and can be switched off in the app.

## Limits

- Passwords can't be changed or reset, because the app doesn't collect email addresses.
- [docs/security.md](docs/security.md) lists what the app defends against and what it doesn't.
- The BM25 indexes live in one process, so running several servers would need a shared index, such as Postgres full-text search.
- Only PDF, Word (`.docx`), text and Markdown files are supported, up to 20 MB and 200,000 characters each and 10 per user. Scanned PDFs are refused, because they hold pictures of text. Reading PDFs needs a browser from 2024 or later.
- On Gemini's free tier, documents over about 30 pages can take a few minutes, because it embeds 100 chunks a minute.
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

Open http://localhost:8000 and create an account. API docs are at http://localhost:8000/docs when `APP_ENV=development`.

Accounts and documents are kept in `backend/local.db`. For frontend work, run `npm run dev` in `frontend` while the backend is running.

To try it out, upload [docs/samples/sunrise-cafe.md](docs/samples/sunrise-cafe.md) and ask "The coffee machine shows E17, what do I do?"

## Test

```bash
cd backend
pytest
ruff check .
ruff format --check .
```

The tests run the real API with a SQLite database. Gemini and Cohere are replaced with fakes, so no keys are needed. CI runs the same commands, repeats the integration tests on Postgres with pgvector, checks packages for known vulnerabilities, and builds the Docker image.

## Deploy for free

1. Create a free Postgres database at [Neon](https://neon.com) and copy its connection string. Without it, accounts and documents are lost whenever the server restarts.
2. In [Render](https://dashboard.render.com), choose **New > Blueprint** and select this repository. Render reads `render.yaml`.
3. Enter the values when asked: the Neon connection string as `DATABASE_URL`, and the Gemini and Cohere keys. For `SIGNUP_CODE`, choose a code and give it to the people you want to let in.
4. Open the `onrender.com` address that Render shows, on a computer or a phone.

Render's free tier sleeps after 15 idle minutes, so the first visit after that takes about a minute. Nothing is lost, because the data is in Neon.
