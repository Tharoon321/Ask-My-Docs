"""Rate limits, counted in the database so a restart doesn't reset them."""

import hashlib
import time

from sqlalchemy import delete, text

from app.core.database import Database, RateLimit


class RateLimitError(Exception):
    def __init__(self, retry_after: int):
        super().__init__(f"retry after {retry_after} seconds")
        self.retry_after = retry_after


# One statement, so two requests at the same moment can't both read the old count.
COUNT_HIT = text("""
    INSERT INTO rate_limits (key, hits, expires_at) VALUES (:key, 1, :expires_at)
    ON CONFLICT (key) DO UPDATE SET hits = rate_limits.hits + 1
    RETURNING hits
""")


def count(name: str, limit: tuple[int, int]) -> None:
    """Count one use of `name`, and raise RateLimitError when it is over the limit."""
    allowed, seconds = limit
    now = int(time.time())
    window = now // seconds
    expires_at = (window + 1) * seconds
    # Hashed, so the table doesn't become a log of names and IP addresses.
    key = hashlib.sha256(f"{name}|{seconds}|{window}".encode()).hexdigest()

    with Database.begin() as db:
        hits = db.execute(COUNT_HIT, {"key": key, "expires_at": expires_at}).scalar()
        if hits == 1:
            db.execute(delete(RateLimit).where(RateLimit.expires_at < now))
    if hits > allowed:
        raise RateLimitError(expires_at - now)
