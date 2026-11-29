from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.config import settings
from app.services.embedding_service import embed_query
from app.services.vector_service import search_chunks

router = APIRouter(prefix="/api", tags=["Search"])

class SearchRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    category: str | None = None
    top_k: int = Field(default=settings.TOP_K, ge=1, le=15)

@router.post("/search")
def semantic_search(payload: SearchRequest):
    try:
        vector = embed_query(payload.question)
        matches = search_chunks(vector, payload.top_k, payload.category)
        return {"query": payload.question, "total": len(matches), "results": matches}
    except Exception as exc:
        raise HTTPException(500, str(exc))
