import hashlib
from datetime import datetime, timezone

from app.config import settings
from app.database.mongodb import (
    metadata_collection,
    blob_collection,
    index_collection,
)
from app.services.extraction_service import extract_text
from app.services.chunking_service import split_into_chunks
from app.services.vector_service import upsert_document_chunks


VECTOR_STORE_NAME = "mongodb_atlas_autoembed"


def index_one(document_id: str, force: bool = False):
    meta = metadata_collection.find_one({"document_id": document_id})
    blob = blob_collection.find_one({"document_id": document_id})

    if not meta or not blob:
        raise ValueError(f"Metadata or blob missing for {document_id}")

    raw = bytes(blob["file_data"])
    text = extract_text(
        raw,
        blob["filename"],
        blob.get("content_type", "")
    )

    if not text.strip():
        raise ValueError(
            "No extractable text. Scanned PDFs need OCR support."
        )

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    previous = index_collection.find_one({"document_id": document_id})

    # Existing ChromaDB index records are deliberately not treated as
    # completed Atlas indexes. This causes a one-time migration/re-index.
    already_indexed_here = (
        previous
        and previous.get("content_hash") == digest
        and previous.get("indexing_status") == "completed"
        and previous.get("vector_store") == VECTOR_STORE_NAME
        and previous.get("embedding_model") == settings.VOYAGE_MODEL
    )

    if already_indexed_here and not force:
        return {
            "document_id": document_id,
            "status": "skipped",
            "total_chunks": previous.get("total_chunks", 0),
        }

    chunks = split_into_chunks(text)
    count = upsert_document_chunks(document_id, meta, chunks)

    index_collection.update_one(
        {"document_id": document_id},
        {
            "$set": {
                "indexing_status": "completed",
                "total_chunks": count,
                "vector_store": VECTOR_STORE_NAME,
                "embedding_model": settings.VOYAGE_MODEL,
                "content_hash": digest,
                "indexed_at": datetime.now(timezone.utc),
                "error": None,
            }
        },
        upsert=True,
    )

    return {
        "document_id": document_id,
        "status": "completed",
        "total_chunks": count,
    }


def index_all(force: bool = False):
    results = []

    for meta in metadata_collection.find(
        {"status": "active"},
        {"document_id": 1}
    ):
        document_id = meta["document_id"]

        try:
            results.append(index_one(document_id, force=force))
        except Exception as exc:
            index_collection.update_one(
                {"document_id": document_id},
                {
                    "$set": {
                        "indexing_status": "failed",
                        "vector_store": VECTOR_STORE_NAME,
                        "error": str(exc),
                        "indexed_at": datetime.now(timezone.utc),
                    }
                },
                upsert=True,
            )
            results.append({
                "document_id": document_id,
                "status": "failed",
                "error": str(exc),
            })

    return {
        "total_documents": len(results),
        "completed": sum(
            item["status"] == "completed" for item in results
        ),
        "skipped": sum(
            item["status"] == "skipped" for item in results
        ),
        "failed": sum(
            item["status"] == "failed" for item in results
        ),
        "results": results,
        "note": (
            "Atlas generates embeddings asynchronously. Search results "
            "become available after the Vector Search index is READY."
        ),
    }
