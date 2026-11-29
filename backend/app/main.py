import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import httpx

from app.config import settings
from app.database.mongodb import (
    ping_mongodb,
    chunks_collection,
)
from app.routes.document_routes import router as document_router
from app.routes.indexing_routes import router as indexing_router
from app.routes.search_routes import router as search_router
from app.routes.chat_routes import router as chat_router


logger = logging.getLogger(__name__)

allowed_origins = [
    origin.strip().rstrip("/")
    for origin in settings.CORS_ORIGIN.split(",")
    if origin.strip()
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("DocuMind AI application starting")
    yield
    logger.info("DocuMind AI application shutting down")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Oracle technology document search and RAG assistant",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "message": "API is running",
    }


@app.get("/health")
async def health():
    """Return independent health checks for the API, MongoDB/Atlas, and Copilot."""
    result = {
        "backend": {"connected": True, "service": settings.APP_NAME},
        "api": "healthy",
        "mongodb": {"connected": False, "database": settings.MONGODB_DATABASE},
        "vector_store": {
            "provider": "mongodb_atlas",
            "connected": False,
            "collection": settings.CHUNKS_COLLECTION,
            "index_name": settings.VECTOR_SEARCH_INDEX,
            "embedding_model": settings.VOYAGE_MODEL,
        },
        "copilot": {"connected": False, "configured": bool(settings.COPILOT_RUNTIME_URL)},
    }

    try:
        result["mongodb"] = ping_mongodb()
        result["vector_store"] = {
            "provider": "mongodb_atlas",
            "connected": True,
            "collection": chunks_collection.name,
            "total_chunks": chunks_collection.count_documents({}),
            "index_name": settings.VECTOR_SEARCH_INDEX,
            "embedding_model": settings.VOYAGE_MODEL,
        }
    except Exception:
        logger.exception("MongoDB health check failed")
        result["mongodb"] = {
            "connected": False,
            "database": settings.MONGODB_DATABASE,
            "error": "MongoDB connection failed",
        }

    runtime_url = settings.COPILOT_RUNTIME_URL.strip().rstrip("/")
    if runtime_url:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(6.0, connect=3.0)) as client:
                response = await client.get(f"{runtime_url}/health")
                response.raise_for_status()
                payload = response.json()
                result["copilot"] = {
                    "connected": payload.get("status") == "ok",
                    "service": payload.get("service", "Copilot Runtime"),
                    "http_status": response.status_code,
                }
        except Exception as exc:
            logger.warning("Copilot health check failed: %s", type(exc).__name__)
            result["copilot"] = {
                "connected": False,
                "configured": True,
                "error": "Copilot runtime is unavailable",
            }
    else:
        result["copilot"] = {
            "connected": False,
            "configured": False,
            "error": "COPILOT_RUNTIME_URL is not configured",
        }

    return result


app.include_router(document_router)
app.include_router(indexing_router)
app.include_router(search_router)
app.include_router(chat_router)
