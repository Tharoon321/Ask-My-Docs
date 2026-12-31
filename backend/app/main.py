"""Builds the app: security, API routes, error handlers and the React frontend."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.errors import register_error_handlers
from app.api.routes import private, public
from app.api.security import SecurityMiddleware
from app.core.config import DEVELOPMENT
from app.core.database import create_tables

FRONTEND = Path(__file__).parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Ask My Docs",
        lifespan=lifespan,
        # The API description helps attackers more than users, so it stays local.
        openapi_url="/openapi.json" if DEVELOPMENT else None,
    )
    app.add_middleware(SecurityMiddleware)
    register_error_handlers(app)
    app.include_router(public.router)
    app.include_router(private.router)

    # Must come last: "/" matches every path the API routes above did not.
    if FRONTEND.exists():
        app.mount("/", StaticFiles(directory=FRONTEND, html=True))
    return app


app = create_app()
