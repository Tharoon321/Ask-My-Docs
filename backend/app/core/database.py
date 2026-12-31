"""The database: accounts, login sessions, rate limit counters and document chunks.

SQLite on a developer's machine, Postgres on a server. Times are stored as Unix
seconds, which mean the same thing in both.
"""

import json
import math

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Index, String, Text, create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.core.config import DATABASE_URL, EMBEDDING_SIZE


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[int]


class LoginSession(Base):
    __tablename__ = "login_sessions"

    # The hash of the cookie, never the cookie, so a leaked table logs nobody in.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[int] = mapped_column(index=True)


class RateLimit(Base):
    __tablename__ = "rate_limits"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    hits: Mapped[int]
    expires_at: Mapped[int] = mapped_column(index=True)


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (Index("chunks_by_document", "owner", "document"),)

    id: Mapped[int] = mapped_column(primary_key=True)  # also the order in the document
    owner: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    document: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_SIZE))


def cosine_distance(a: str, b: str) -> float:
    """What pgvector's function of the same name does, for SQLite: 0 = same meaning."""
    x, y = json.loads(a), json.loads(b)
    return 1 - math.sumprod(x, y) / (math.hypot(*x) * math.hypot(*y))


def make_engine(url: str) -> Engine:
    # Hosts hand out postgres:// or postgresql://. Name the driver we install.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url.removeprefix(prefix)

    # Hosted databases often share connections between clients (Neon's "pooled" URL),
    # where a prepared statement can be missing the next time it is used.
    options = {"prepare_threshold": None} if url.startswith("postgresql") else {}

    # pool_pre_ping: free databases sleep, which silently closes old connections.
    engine = create_engine(url, pool_pre_ping=True, connect_args=options)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def set_up_sqlite(connection, _record):
            connection.execute("PRAGMA foreign_keys = ON")
            connection.create_function("cosine_distance", 2, cosine_distance)

    return engine


engine = make_engine(DATABASE_URL)
Database = sessionmaker(engine, expire_on_commit=False)


def create_tables() -> None:
    engine = Database.kw["bind"]
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
