
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.mongodb import ping_mongodb
from app.database.chroma import collection

from app.routes.document_routes import router as document_router
from app.routes.indexing_routes import router as indexing_router
from app.routes.search_routes import router as search_router
from app.routes.chat_routes import router as chat_router


logger = logging.getLogger(__name__)


# Read comma-separated frontend URLs from environment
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
    lifespan=lifespan
)


# CORS configuration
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
        "message": "API is running"
    }


@app.get("/health")
def health():

    result = {
        "api": "healthy",
        "mongodb": {"connected": False},
        "chromadb": {"connected": False}
    }

    # MongoDB health check
    try:
        result["mongodb"] = ping_mongodb()

    except Exception:
        logger.exception("MongoDB health check failed")

        result["mongodb"] = {
            "connected": False,
            "error": "MongoDB connection failed"
        }

    # ChromaDB health check
    try:
        result["chromadb"] = {
            "connected": True,
            "collection": collection.name,
            "total_chunks": collection.count()
        }

    except Exception:
        logger.exception("ChromaDB health check failed")

        result["chromadb"] = {
            "connected": False,
            "error": "ChromaDB health check failed"
        }

    return result


# Register API routers
app.include_router(document_router)
app.include_router(indexing_router)
app.include_router(search_router)
app.include_router(chat_router)
