from contextlib import asynccontextmanager
from fastapi import FastAPI
from groq import AsyncGroq
from app.api.v1 import auth, documents, health, tickets, workspaces
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    app.state.llm_client = None
    if settings.GROQ_API_KEY and settings.GROQ_API_KEY.get_secret_value():
        app.state.llm_client = AsyncGroq(
            api_key=settings.GROQ_API_KEY.get_secret_value(),
            timeout=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    try:
        yield
    finally:
        if app.state.llm_client is not None:
            await app.state.llm_client.close()


app = FastAPI(title=settings.APP_NAME, version="0.2.0", lifespan=lifespan)
app.add_middleware(RequestContextMiddleware)
app.include_router(health.router)
for router in (auth.router, workspaces.router, tickets.router, documents.router):
    app.include_router(router, prefix=settings.API_V1_PREFIX)
