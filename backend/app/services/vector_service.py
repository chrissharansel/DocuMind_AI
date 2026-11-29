from app.database.chroma import collection

def upsert_document_chunks(document_id, metadata, chunks, embeddings):
    ids = [f"{document_id}::chunk::{i}" for i in range(len(chunks))]
    metadatas = []
    for i in range(len(chunks)):
        metadatas.append({
            "document_id": str(document_id),
            "title": str(metadata.get("title", "Untitled")),
            "category": str(metadata.get("category", "General")),
            "author": str(metadata.get("author", "Unknown")),
            "document_type": str(metadata.get("document_type", "document")),
            "chunk_index": i,
        })

    if ids:
        collection.upsert(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)

    previous = collection.get(where={"document_id": str(document_id)}, include=[])
    expected = set(ids)
    stale = [item_id for item_id in previous.get("ids", []) if item_id not in expected]
    if stale:
        collection.delete(ids=stale)
    return len(ids)

def search_chunks(query_embedding, top_k=5, category=None):
    where = {"category": category} if category else None
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"]
    )
    matches = []
    if result.get("ids"):
        for i, chunk_id in enumerate(result["ids"][0]):
            matches.append({
                "chunk_id": chunk_id,
                "content": result["documents"][0][i],
                "metadata": result["metadatas"][0][i],
                "distance": result["distances"][0][i],
            })
    return matches
