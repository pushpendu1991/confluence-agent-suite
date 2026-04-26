from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI

from confluence_gpt.routes import router

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Confluence Agent API",
        description=(
            "Create and manage Confluence pages with AI-powered content generation. "
            "Designed to be used as Custom GPT Actions."
        ),
        version="1.0.0",
        lifespan=lifespan,
        servers=[
            {"url": os.getenv("API_BASE_URL", "http://localhost:8000"), "description": "API server"}
        ],
    )
    app.include_router(router, prefix="/api")
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("confluence_gpt.app:app", host="0.0.0.0", port=8000, reload=True)
