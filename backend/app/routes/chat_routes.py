import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.database.mongodb import chat_history_collection
from app.services.vector_service import search_chunks
from app.services.llm_service import generate_answer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    category: str | None = None
    top_k: int = Field(default=settings.TOP_K, ge=1, le=10)
    session_id: str | None = None


@router.post("")
async def chat(payload: ChatRequest):
    try:
        logger.info("CHAT: request received")
        logger.info("CHAT: starting MongoDB Atlas Vector Search")
        matches = search_chunks(
            payload.question,
            payload.top_k,
            payload.category,
        )
        logger.info("CHAT: vector search completed; retrieved_chunks=%s", len(matches))

        logger.info("CHAT: starting Copilot answer generation")
        answer = await generate_answer(payload.question, matches)
        logger.info("CHAT: Copilot answer generation completed")

        sources = []
        seen = set()
        for match in matches:
            meta = match.get("metadata", {})
            doc_id = meta.get("document_id")
            if doc_id and doc_id not in seen:
                seen.add(doc_id)
                sources.append({
                    "document_id": doc_id,
                    "title": meta.get("title"),
                    "category": meta.get("category"),
                    "author": meta.get("author"),
                    "chunk_index": meta.get("chunk_index"),
                })

        chat_history_collection.insert_one({
            "session_id": payload.session_id,
            "question": payload.question,
            "answer": answer,
            "sources": sources,
            "created_at": datetime.now(timezone.utc),
        })

        return {
            "answer": answer,
            "sources": sources,
            "retrieved_chunks": len(matches),
        }

    except Exception as exc:
        logger.exception("CHAT: request failed")
        # Keep internal SDK/database details in server logs, not API responses.
        raise HTTPException(500, "Chat generation failed. Check backend logs.") from exc
