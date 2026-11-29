from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from app.config import settings
from app.database.mongodb import db
from app.services.embedding_service import embed_query
from app.services.vector_service import search_chunks
from app.services.llm_service import generate_answer

router = APIRouter(prefix="/api/chat", tags=["Chat"])

class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    category: str | None = None
    top_k: int = Field(default=settings.TOP_K, ge=1, le=10)
    session_id: str | None = None

@router.post("")
async def chat(payload: ChatRequest):
    try:
        vector = embed_query(payload.question)
        matches = search_chunks(vector, payload.top_k, payload.category)
        answer = await generate_answer(payload.question, matches)
        sources = []
        seen = set()
        for match in matches:
            meta = match["metadata"]
            doc_id = meta["document_id"]
            if doc_id not in seen:
                seen.add(doc_id)
                sources.append({
                    "document_id": doc_id,
                    "title": meta.get("title"),
                    "category": meta.get("category"),
                    "author": meta.get("author"),
                    "chunk_index": meta.get("chunk_index")
                })

        db["chat_history"].insert_one({
            "session_id": payload.session_id,
            "question": payload.question,
            "answer": answer,
            "sources": sources,
            "created_at": datetime.now(timezone.utc)
        })
        return {"answer": answer, "sources": sources, "retrieved_chunks": len(matches)}
    except Exception as exc:
        raise HTTPException(500, f"Chat failed: {exc}")
