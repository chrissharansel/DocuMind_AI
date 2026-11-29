import hashlib
from datetime import datetime, timezone
from app.database.mongodb import metadata_collection, blob_collection, index_collection
from app.services.extraction_service import extract_text
from app.services.chunking_service import split_into_chunks
from app.services.embedding_service import embed_texts
from app.services.vector_service import upsert_document_chunks

def index_one(document_id: str):
    meta = metadata_collection.find_one({"document_id": document_id})
    blob = blob_collection.find_one({"document_id": document_id})
    if not meta or not blob:
        raise ValueError(f"Metadata or blob missing for {document_id}")

    raw = bytes(blob["file_data"])
    text = extract_text(raw, blob["filename"], blob.get("content_type", ""))
    if not text.strip():
        raise ValueError("No extractable text. Scanned PDFs need OCR support.")

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    previous = index_collection.find_one({"document_id": document_id})
    if previous and previous.get("content_hash") == digest and previous.get("indexing_status") == "completed":
        return {"document_id": document_id, "status": "skipped", "total_chunks": previous.get("total_chunks", 0)}

    chunks = split_into_chunks(text)
    embeddings = embed_texts(chunks)
    count = upsert_document_chunks(document_id, meta, chunks, embeddings)

    index_collection.update_one(
        {"document_id": document_id},
        {"$set": {
            "indexing_status": "completed",
            "total_chunks": count,
            "embedding_model": "configured-in-.env",
            "content_hash": digest,
            "indexed_at": datetime.now(timezone.utc),
            "error": None
        }},
        upsert=True
    )
    return {"document_id": document_id, "status": "completed", "total_chunks": count}

def index_all():
    results = []
    for meta in metadata_collection.find({"status": "active"}, {"document_id": 1}):
        document_id = meta["document_id"]
        try:
            results.append(index_one(document_id))
        except Exception as exc:
            index_collection.update_one(
                {"document_id": document_id},
                {"$set": {
                    "indexing_status": "failed",
                    "error": str(exc),
                    "indexed_at": datetime.now(timezone.utc)
                }},
                upsert=True
            )
            results.append({"document_id": document_id, "status": "failed", "error": str(exc)})

    return {
        "total_documents": len(results),
        "completed": sum(x["status"] == "completed" for x in results),
        "skipped": sum(x["status"] == "skipped" for x in results),
        "failed": sum(x["status"] == "failed" for x in results),
        "results": results
    }
