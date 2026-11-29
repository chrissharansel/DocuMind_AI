from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database.mongodb import ping_mongodb, ensure_indexes
from app.database.chroma import collection
from app.routes.document_routes import router as document_router
from app.routes.indexing_routes import router as indexing_router
from app.routes.search_routes import router as search_router
from app.routes.chat_routes import router as chat_router

app = FastAPI(title=settings.APP_NAME, version="1.0.0",
              description="Oracle technology document search and RAG assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    ensure_indexes()

@app.get("/")
def root():
    return {"app": settings.APP_NAME, "message": "API is running"}

@app.get("/health")
def health():
    mongo = ping_mongodb()
    return {
        "api": "healthy",
        "mongodb": mongo,
        "chromadb": {"collection": collection.name, "total_chunks": collection.count()}
    }

app.include_router(document_router)
app.include_router(indexing_router)
app.include_router(search_router)
app.include_router(chat_router)
