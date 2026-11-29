"""One-time migration from ChromaDB indexing records to Atlas AutoEmbed.

Run from the backend directory:
    python -m scripts.reindex_existing

This reads the existing MongoDB metadata and blobs, extracts and chunks
the original documents, then upserts text chunks into document_chunks.
It does not delete original documents or the old ChromaDB data.
"""
from app.services.indexing_service import index_all


if __name__ == "__main__":
    result = index_all(force=True)
    print("Atlas chunk migration completed.")
    print(result)
