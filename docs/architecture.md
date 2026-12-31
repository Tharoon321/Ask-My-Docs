# Architecture

How the code is organized, and which files run when someone uploads a document or asks a question. [security.md](security.md) covers the defences.

## Layers

| Layer | Folder | Responsibility | Must not |
| --- | --- | --- | --- |
| API | `backend/app/api` | Validate requests, shape responses, turn errors into status codes | Contain RAG logic |
| Services | `backend/app/services` | Put pipeline stages together into one user action | Know about HTTP |
| RAG | `backend/app/rag` | One pipeline stage per file | Know about HTTP or services |
| Core | `backend/app/core` | Settings, API clients, SQL database, password hashing | Import from any other layer |

Imports only point downwards in this table. This keeps changes local: replacing Cohere touches `rag/reranking.py` and `core/`, and nothing in the API layer changes.

## Every request

1. `api/security.py` refuses requests that come from another site or are too large, and adds security headers to the response.
2. `api/routes/public.py` holds the few endpoints that work without a login: health, sign up, log in and log out.
3. Everything else is in `api/routes/private.py`. `api/dependencies.py` reads the session cookie, and `services/accounts.py` finds the user it belongs to. No user means a 401.

The user's id is passed down as `owner` through the services to `rag/vector_store.py`, which filters every search by it.

## Uploading a document

In the browser, `frontend/src/files/readFile.js` gets the text out of the file. PDFs go through `readPdf.js`, which uses Mozilla's pdf.js, and Word files through `readWord.js`. Then the text is sent to `POST /api/documents`.

1. `api/schemas.py` checks the name and text lengths.
2. `services/documents.py` checks the user's limits, then runs the steps below in order.
3. `rag/chunking.py` splits the text into 200-word chunks that share 40 words.
4. `rag/embeddings.py` turns each chunk into a 768-number vector, 50 chunks per call. If Gemini's limit per minute is reached, it waits and continues.
5. `rag/vector_store.py` deletes the old version of the document and saves the new chunks, in one transaction.
6. `rag/keyword_search.py` drops the owner's in-memory index, so the next question rebuilds it.

If Gemini or the database fails, the old version is still there.

## Asking a question

`POST /api/ask`

1. `services/questions.py` checks the user's limits, then calls retrieval and generation.
2. `rag/retrieval.py` runs the retrieval stages:
   1. `rag/keyword_search.py` returns up to 20 chunks by BM25 score.
   2. `rag/vector_store.py` returns up to 20 chunks by cosine similarity.
   3. `rag/fusion.py` merges the two lists by rank.
   4. `rag/reranking.py` keeps the best 5.
3. `rag/generation.py` sends `rag/prompts.py` to Gemini. With no chunks, it skips the call.
4. `rag/citations.py` removes citations to sources that do not exist.

## When a service fails

| Failure | What the user gets |
| --- | --- |
| Cohere is down | An answer based on the fused order. The error is logged. |
| Gemini fails after its retries | 503, "The AI service is busy. Try again in a minute." |
| A limit is reached | 429 with the time to wait |
| Anything unexpected | 500 with a generic message. Details go to the log only. |

## Where to make common changes

| Change | File |
| --- | --- |
| Chunk size, number of candidates, model names, limits | `core/config.py` |
| How the assistant answers | `rag/prompts.py` |
| Support another file type | `frontend/src/files/readFile.js` |
| Add an endpoint | `api/routes/private.py` and `api/schemas.py` |

`EMBEDDING_MODEL` and `EMBEDDING_SIZE` are different from the other settings. Vectors made by different models cannot be compared, so changing either one means emptying the `chunks` table and uploading every document again.
