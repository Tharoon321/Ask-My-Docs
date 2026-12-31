# Security

What the app defends against, where the code is, and what it does not cover. Each row in the first table has a test in `backend/tests/integration/`, except harmful files and the last two.

## Defences

| Attack | Defence | Code |
| --- | --- | --- |
| Reading another user's documents | Every query for chunks filters by owner, and the keyword index is separate for each user | `rag/vector_store.py`, `rag/keyword_search.py` |
| Using an endpoint without logging in | The private router requires a login for every endpoint on it | `api/routes/private.py` |
| Stealing passwords from the database | Argon2id hashes. Plain passwords are never stored or logged | `core/passwords.py` |
| Stealing sessions from the database | Only a SHA-256 hash of each session token is stored | `services/accounts.py` |
| Guessing passwords | Limits per address, per user and address, and per user. At least 12 characters | `services/limits.py`, `core/config.py` |
| Finding out which usernames exist by logging in | Same message for a wrong name and a wrong password, and a hash is computed in both cases | `services/accounts.py` |
| Script injection (XSS) | React escapes text, and the Content Security Policy only runs scripts from this server. The session cookie is `HttpOnly`, so scripts can't read it | `api/security.py` |
| Requests from other sites (CSRF) | `SameSite=Strict` cookie, plus a check of `Origin` and `Sec-Fetch-Site` | `api/security.py` |
| Clickjacking | `frame-ancestors 'none'` | `api/security.py` |
| SQL injection | All queries use bound parameters | `services/`, `rag/vector_store.py` |
| Using up the free AI quota | Limits per user and for the whole app. An invite code can close sign-up | `core/config.py` |
| Huge requests | Bodies over 1.5 MB are refused while they are still arriving | `api/security.py` |
| Harmful PDF and Word files | They are read in the user's own browser. The server only accepts text | `frontend/src/files/` |
| Leaking details in errors | Users see a short message. Validation errors don't repeat the input | `api/errors.py` |
| Taking over the container | The server doesn't run as root | `Dockerfile` |
| Packages with known holes | `pip-audit` and `npm audit` run in CI | `.github/workflows/ci.yml` |

## What is not covered

No app is safe from every attack. These are the known gaps:

- **Large traffic floods (DDoS).** The app limits what each user can do, but a flood has to be stopped by the hosting provider.
- **Prompt injection.** The model is told to ignore commands inside documents, but it can still be fooled. The damage is limited: it only sees the user's own documents, and it can't take any actions.
- **A stolen password.** There is no second factor, and no way to change or reset a password. A session lasts 7 days.
- **Locking someone out.** 50 wrong guesses in an hour block new logins for that username until the hour ends. People who are already logged in are not affected.
- **Sign-up reveals taken usernames.** It has to, so the name can be changed.
- **Trust in providers.** Document text is stored in Neon and sent to Gemini and Cohere. On its free tier, Google may use it to improve its products.
- **Visitor addresses on Render.** The limiter reads `cf-connecting-ip`. This has not been confirmed on a live deployment. If it is wrong, limits per address are weaker, but limits per user still work.

This list comes from the developer's own review and tests, not from an independent audit.
