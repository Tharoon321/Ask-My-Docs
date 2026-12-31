"""Every setting in one place: model names, tuning numbers, limits and secrets.

Nothing here talks to the network. The API clients are created in clients.py.
"""

import os

from dotenv import load_dotenv

load_dotenv()

MINUTE = 60
HOUR = 60 * MINUTE
DAY = 24 * HOUR


def read_secret(name: str) -> str:
    # strip() because keys pasted into a hosting dashboard often carry a newline.
    return os.getenv(name, "").strip()


# Anything except "development" gets the strict settings, so forgetting to set
# this on a server is safe.
DEVELOPMENT = os.getenv("APP_ENV", "production").strip() == "development"

# Secrets
GEMINI_API_KEY = read_secret("GEMINI_API_KEY")
CO_API_KEY = read_secret("CO_API_KEY")
DATABASE_URL = read_secret("DATABASE_URL") or "sqlite:///./local.db"
SIGNUP_CODE = read_secret("SIGNUP_CODE")  # when set, signing up requires it

# Models
EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_SIZE = 768  # must match the size of the vectors already stored
RERANK_MODEL = "rerank-v3.5"
ANSWER_MODEL = os.getenv("ANSWER_MODEL", "gemini-3.5-flash-lite")

# Chunking, in words
CHUNK_SIZE = 200
CHUNK_OVERLAP = 40

# Retrieval
CANDIDATES = 20  # how many chunks each search contributes
RRF_K = 60  # standard constant; stops the top ranks from dominating
TOP_K = 5  # how many chunks the model gets to read

# Accounts
SESSION_LENGTH = 7 * DAY
MIN_PASSWORD_LENGTH = 12

# Proxies put the visitor's address in a header. Only name a header here that the
# proxy overwrites, because a visitor can send any other header with a fake value.
CLIENT_IP_HEADER = os.getenv("CLIENT_IP_HEADER", "").strip()

# Limits as (how many, per how many seconds)
LOGIN_PER_IP = (30, 15 * MINUTE)
LOGIN_PER_USER_AND_IP = (10, 15 * MINUTE)
LOGIN_PER_USER = (50, HOUR)
SIGNUP_PER_IP = (5, HOUR)
SIGNUP_TOTAL = (50, DAY)
ASK_PER_USER = [(10, MINUTE), (50, DAY)]
ASK_TOTAL = (500, DAY)
UPLOAD_PER_USER = [(10, MINUTE), (30, DAY)]
UPLOAD_TOTAL = (300, DAY)
MAX_DOCUMENTS_PER_USER = 10
MAX_BODY_BYTES = 1_500_000
