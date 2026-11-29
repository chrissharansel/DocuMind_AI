# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware
# from app.config import settings
# from app.database.mongodb import ping_mongodb, ensure_indexes
# from app.database.chroma import collection
# from app.routes.document_routes import router as document_router
# from app.routes.indexing_routes import router as indexing_router
# from app.routes.search_routes import router as search_router
# from app.routes.chat_routes import router as chat_router

# app = FastAPI(title=settings.APP_NAME, version="1.0.0",
#               description="Oracle technology document search and RAG assistant")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["http://localhost:5173"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# @app.on_event("startup")
# def startup():
#     ensure_indexes()

# @app.get("/")
# def root():
#     return {"app": settings.APP_NAME, "message": "API is running"}

# @app.get("/health")
# def health():
#     mongo = ping_mongodb()
#     return {
#         "api": "healthy",
#         "mongodb": mongo,
#         "chromadb": {"collection": collection.name, "total_chunks": collection.count()}
#     }

# app.include_router(document_router)
# app.include_router(indexing_router)
# app.include_router(search_router)
# app.include_router(chat_router)



import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.mongodb import ping_mongodb, ensure_indexes
from app.database.chroma import collection

from app.routes.document_routes import router as document_router
from app.routes.indexing_routes import router as indexing_router
from app.routes.search_routes import router as search_router
from app.routes.chat_routes import router as chat_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("DocuMind AI application starting")

    # Do not block application startup with database operations.
    yield

    logger.info("DocuMind AI application shutting down")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Oracle technology document search and RAG assistant",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        # Add your deployed frontend URL here.
    ],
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

    # Check MongoDB independently.
    try:
        result["mongodb"] = ping_mongodb()
    except Exception:
        logger.exception("MongoDB health check failed")
        result["mongodb"] = {
            "connected": False,
            "error": "MongoDB connection failed"
        }

    # Check ChromaDB independently.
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


@app.post("/admin/initialize-database")
def initialize_database():
    """
    Create MongoDB indexes after the web server is running.
    """
    try:
        ensure_indexes()

        return {
            "success": True,
            "message": "MongoDB indexes created successfully"
        }

    except Exception:
        logger.exception("MongoDB initialization failed")
        return {
            "success": False,
            "message": "MongoDB index initialization failed"
        }


app.include_router(document_router)
app.include_router(indexing_router)
app.include_router(search_router)
app.include_router(chat_router)
