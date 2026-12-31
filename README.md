<div align="center">

# Ask My Docs

**Ask questions about your own documents and receive short answers with their sources.**

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![Postgres](https://img.shields.io/badge/Postgres-pgvector-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

**Live demo: [https://ask-my-docs-rwj3.onrender.com](https://ask-my-docs-rwj3.onrender.com)**

[Architecture](docs/architecture.md) · [Security](docs/security.md)

</div>

![A question answered from an uploaded PDF, with the cited passage open](docs/screenshot.jpg)

> The demo runs on a free server that sleeps when it is idle, so the first visit may take a minute to load. Anyone can create an account, and a sample handbook is included for a quick test.

## Overview

Ask My Docs is a full-stack application built on Retrieval-Augmented Generation (RAG). A user uploads documents and asks questions in plain English. The answer is written from passages found in those documents, and every citation opens the original text so that the reader can check it.

When the documents do not contain the answer, the model is instructed to say so.

## Features

- **Hybrid search.** Keyword and vector search run together, which covers exact terms such as error codes as well as questions that are worded differently from the document.
- **Cited answers.** Each source number opens the passage behind the answer. Citations that point to a source that does not exist are removed.
- **Common file types.** PDF, Word (`.docx`), text and Markdown files are supported.
- **Private accounts.** Every user has a separate library, and all queries are filtered by owner.
- **Works on phones.** The layout adapts to small screens, and the 3D scene can be switched off.

<div align="center">
<img src="docs/screenshot-phone.jpg" alt="The app on a phone" width="280">
</div>

## How it works

**Uploading a document**

```mermaid
flowchart LR
    A[Read the file<br/>in the browser] --> B[Split into<br/>200-word chunks] --> C[Embed<br/>with Gemini] --> D[(Postgres<br/>+ pgvector)]
```

Neighbouring chunks share 40 words, so a sentence on a boundary stays complete in at least one of them. Gemini converts each chunk into a vector of 768 numbers that represents its meaning. Uploading a file with the same name replaces the earlier version.

**Asking a question**

```mermaid
flowchart TD
    Q[Question] --> K[Keyword search<br/>BM25]
    Q --> V[Vector search<br/>pgvector]
    K --> F[Merge both rankings<br/>Reciprocal Rank Fusion]
    V --> F
    F --> R[Keep the best five<br/>Cohere Rerank]
    R --> G[Write the answer<br/>Gemini]
    G --> C[Check the citations]
```

The two searches score results on different scales. For that reason, their rankings are merged by position. A Cohere model then reads the question next to each candidate and selects five chunks, which are the only text Gemini receives.

## Technology

| Area | Tools |
| --- | --- |
| Backend | Python 3.12, FastAPI, SQLAlchemy |
| Frontend | React 19, Vite, three.js |
| Database | Postgres with pgvector on the server, SQLite for local work |
| AI services | Gemini for embeddings and answers, Cohere for reranking |
| Security | Argon2id password hashing, server-side sessions, rate limits, Content Security Policy |
| Delivery | Docker, GitHub Actions, Render, Neon |

## Design decisions

| Decision | Reason |
| --- | --- |
| One Postgres database for accounts and vectors | There is a single service to run, and a document is replaced in one transaction. If an upload fails, the earlier version remains. |
| Exact vector search without an index | A user can store ten documents at most, so comparing every chunk is fast and always finds the closest match. |
| Files are read in the browser | An untrusted PDF or Word file is never opened on the server, which also saves memory. |
| Sessions are stored on the server | Logging out ends a session at once. Only a hash of each token is saved. |
| Reranking is optional at run time | If Cohere is unavailable, the failure is logged and the merged ranking is used. |
| One container | FastAPI serves the React build, so the app has one address and needs no CORS configuration. |

## Project structure

```text
backend/
  app/
    api/           Endpoints, request validation and security checks
    services/      Accounts, limits, documents and questions
    rag/           The retrieval pipeline, with one file per stage
    core/          Settings, database and API clients
  tests/           Unit and integration tests
frontend/
  src/
    pages/         Login and workspace
    components/    Parts of a page
    hooks/         State and logic
    files/         Readers for PDF, Word and text files
    scene/         The 3D scene
    api/           Calls to the backend
docs/              Architecture, security notes and sample documents
```

Calls move in one direction, from `api` to `services` to `rag`. The [architecture guide](docs/architecture.md) follows an upload and a question through the code, file by file.

## Getting started

The project requires Python 3.12 and Node.js 24. API keys for [Gemini](https://aistudio.google.com/apikey) and [Cohere](https://dashboard.cohere.com/api-keys) are free.

**1. Build the frontend**

```bash
cd frontend
npm install
npm run build
```

**2. Install the backend**

```bash
cd ../backend
python -m venv .venv
.venv\Scripts\activate          # macOS and Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env          # macOS and Linux: cp .env.example .env
```

**3. Add the two API keys to `.env`, then start the server**

```bash
uvicorn app.main:app --reload
```

The app is then available at http://localhost:8000, and its API documentation at http://localhost:8000/docs. To try it, upload [sunrise-cafe.pdf](docs/samples/sunrise-cafe.pdf) and ask "The coffee machine shows E17, what do I do?"

Local data is kept in `backend/local.db`. During frontend work, `npm run dev` reloads the page after each change while the backend is running.

### Settings

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Embeddings and answers. Required. |
| `CO_API_KEY` | Reranking. Without it, the merged ranking is used. |
| `DATABASE_URL` | Postgres address. SQLite is used when it is empty. |
| `SIGNUP_CODE` | When set, new users must enter this code. |
| `APP_ENV` | `development` enables the API documentation and login over HTTP. |

## Testing

```bash
cd backend
pytest
ruff check .
```

The tests call the real API against a real database. Gemini and Cohere are replaced with fakes, so no keys are needed. On every push, GitHub Actions repeats the integration tests on Postgres and scans the packages for known vulnerabilities. It also builds the Docker image.

## Deployment

1. Create a free Postgres database on [Neon](https://neon.com) and copy its connection string.
2. In [Render](https://dashboard.render.com), select **New > Blueprint** and choose this repository. The configuration is read from `render.yaml`.
3. Enter the connection string as `DATABASE_URL`, followed by the two API keys. To limit who can sign up, add `SIGNUP_CODE` as well.

## Known limitations

- A file can hold up to 200,000 characters, which is about 60 pages. Scanned PDFs are refused because they contain images of text.
- On the free Gemini plan, a document longer than about 30 pages can take a few minutes to process.
- Passwords cannot be reset, as the app does not collect email addresses.
- The citation check confirms that a source exists. It does not confirm that the source supports the sentence.
- Keyword indexes are held in the memory of one process. Running several servers would require a shared index, such as Postgres full-text search.

The [security notes](docs/security.md) describe the defences in place and the gaps that remain.
