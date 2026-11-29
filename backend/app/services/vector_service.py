from app.config import settings
from app.database.mongodb import chunks_collection


def upsert_document_chunks(document_id, metadata, chunks):
    """Store chunk text and metadata.

    Atlas Automated Embeddings generates and maintains the vectors
    asynchronously through the autoEmbed Vector Search index.
    """
    document_id = str(document_id)
    expected_ids = []

    for chunk_index, chunk_text in enumerate(chunks):
        chunk_id = f"{document_id}::chunk::{chunk_index}"
        expected_ids.append(chunk_id)

        chunk_document = {
            "_id": chunk_id,
            "document_id": document_id,
            "chunk_index": chunk_index,
            "text": chunk_text,
            "title": str(metadata.get("title", "Untitled")),
            "category": str(metadata.get("category", "General")),
            "author": str(metadata.get("author", "Unknown")),
            "document_type": str(
                metadata.get("document_type", "document")
            ),
            "file_format": str(metadata.get("file_format", "")),
        }

        chunks_collection.replace_one(
            {"_id": chunk_id},
            chunk_document,
            upsert=True
        )

    # Remove old chunks only after all current chunks have been written.
    stale_filter = {"document_id": document_id}
    if expected_ids:
        stale_filter["_id"] = {"$nin": expected_ids}
    chunks_collection.delete_many(stale_filter)

    return len(expected_ids)


def search_chunks(query_text, top_k=5, category=None):
    """Search text chunks using Atlas Automated Embeddings.

    The query is plain text. Atlas generates the query embedding with
    the Voyage model configured in the Vector Search index.
    """
    vector_search = {
        "index": settings.VECTOR_SEARCH_INDEX,
        "path": "text",
        "query": {"text": query_text},
        "numCandidates": max(100, top_k * 20),
        "limit": top_k,
    }

    if category:
        vector_search["filter"] = {"category": category}

    pipeline = [
        {"$vectorSearch": vector_search},
        {
            "$project": {
                "_id": 1,
                "document_id": 1,
                "chunk_index": 1,
                "text": 1,
                "title": 1,
                "category": 1,
                "author": 1,
                "document_type": 1,
                "file_format": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    results = []
    for item in chunks_collection.aggregate(pipeline):
        metadata = {
            "document_id": item.get("document_id"),
            "title": item.get("title"),
            "category": item.get("category"),
            "author": item.get("author"),
            "document_type": item.get("document_type"),
            "file_format": item.get("file_format"),
            "chunk_index": item.get("chunk_index"),
        }

        results.append({
            "chunk_id": item.get("_id"),
            "content": item.get("text", ""),
            "metadata": metadata,
            # Keep the legacy field name for API compatibility.
            "score": item.get("score", 0.0),
            "distance": None,
        })

    return results
