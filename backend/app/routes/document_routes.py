from fastapi import APIRouter, HTTPException
from app.database.mongodb import metadata_collection, index_collection

router = APIRouter(prefix="/api/documents", tags=["Documents"])

@router.get("")
def list_documents():
    docs = list(metadata_collection.find(
        {"status": "active"},
        {"_id": 0, "document_id": 1, "title": 1, "category": 1,
         "subcategory": 1, "author": 1, "document_type": 1, "file_format": 1, "tags": 1}
    ))
    statuses = {x["document_id"]: x for x in index_collection.find({}, {"_id": 0})}
    for doc in docs:
        state = statuses.get(doc["document_id"], {})
        doc["indexing_status"] = state.get("indexing_status", "pending")
        doc["total_chunks"] = state.get("total_chunks", 0)
    return {"total": len(docs), "documents": docs}

@router.get("/{document_id}")
def get_document(document_id: str):
    doc = metadata_collection.find_one({"document_id": document_id, "status": "active"}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Document not found")
    state = index_collection.find_one({"document_id": document_id}, {"_id": 0})
    doc["indexing"] = state
    return doc
