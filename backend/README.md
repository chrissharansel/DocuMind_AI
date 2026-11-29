# DocuMind AI – MongoDB Atlas Automated Embeddings + RAG

This project uses FastAPI, MongoDB Atlas, MongoDB Atlas Vector Search Automated Embeddings (Voyage AI), and the GitHub Copilot SDK.

## Architecture

- `document_metadata`: document metadata.
- `document_blobs`: original document bytes stored as BSON Binary.
- `document_index_status`: extraction/indexing status and content hashes.
- `document_chunks`: extracted text chunks and source metadata.
- MongoDB Atlas Vector Search index `documind_chunks_auto`: automatically generates and manages Voyage AI embeddings for `document_chunks.text`.
- GitHub Copilot SDK: generates document-grounded answers from retrieved chunks.

ChromaDB, Sentence Transformers, and PyTorch are no longer used by the backend.

## Important feature note

MongoDB Automated Embeddings uses a Vector Search `autoEmbed` index and Voyage AI models. MongoDB documentation currently labels Automated Embeddings as a preview feature in some deployment/documentation contexts. Confirm that it is enabled and supported for your Atlas project, cluster, and region before relying on it in production. Review the current Atlas documentation and service limits.

Official documentation:
- https://www.mongodb.com/docs/vector-search/crud-embeddings/automated-embedding/overview/
- https://www.mongodb.com/docs/vector-search/indexes/vector-search-type/
- https://www.mongodb.com/docs/vector-search/query/aggregation-stages/vector-search-stage/
- https://www.mongodb.com/docs/vector-search/crud-embeddings/automated-embedding/models/

## 1. Configure environment

Copy `.env.example` to `.env` and set your own Atlas URI and Copilot configuration:

```powershell
Copy-Item .env.example .env
```

Set at least:

```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/
MONGODB_DATABASE=documind
CHUNKS_COLLECTION=document_chunks
VECTOR_SEARCH_INDEX=documind_chunks_auto
VOYAGE_MODEL=voyage-4
CORS_ORIGIN=http://localhost:5173
```

Do not commit `.env`, paste credentials into source code, or expose credentials in the frontend.

## 2. Create the Atlas collection

In MongoDB Atlas, open the `documind` database and create a collection named:

`document_chunks`

Keep the existing collections:
- `document_metadata`
- `document_blobs`
- `document_index_status`
- `chat_history`

The migration does not delete or replace original documents.

## 3. Create the Automated Embedding Vector Search index

In Atlas, open **Search & Vector Search** and create a Vector Search index on:

- Database: `documind`
- Collection: `document_chunks`
- Index name: `documind_chunks_auto`

Use the JSON definition in `vector_search_index.json`:

```json
{
  "fields": [
    {
      "type": "autoEmbed",
      "modality": "text",
      "path": "text",
      "model": "voyage-4"
    },
    {
      "type": "filter",
      "path": "document_id"
    },
    {
      "type": "filter",
      "path": "category"
    }
  ]
}
```

The `autoEmbed` field tells Atlas to generate embeddings for `text` with Voyage AI. The filter fields support optional category filtering and document filtering.

Wait until Atlas reports the index status as `READY` after the initial synchronization. Atlas generates embeddings asynchronously, including for existing documents in the collection.

## 4. Install backend dependencies (Windows PowerShell)

```powershell
cd backend
py -3.12 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The backend no longer installs `chromadb`, `sentence-transformers`, or `torch`.

## 5. Load the sample documents (if not already loaded)

If the existing metadata and blobs are already in Atlas, do not reload them.

For a new database:

```powershell
python -m scripts.load_documents
```

The loader upserts metadata and original file bytes by `document_id`.

## 6. Re-index existing documents into MongoDB

Run this once after creating the collection and the Vector Search index:

```powershell
python -m scripts.reindex_existing
```

The migration script:
1. Reads existing active document metadata and original blobs.
2. Extracts PDF, DOCX, TXT, and HTML text using the existing extraction service.
3. Applies the existing chunking configuration.
4. Upserts deterministic chunk IDs into `document_chunks`.
5. Updates `document_index_status` with the new vector-store provider and Voyage model.
6. Leaves original metadata, original blobs, and old ChromaDB data untouched.

The script is safe to rerun: it upserts the same chunk IDs and removes stale chunks for a document only after writing that document's current chunks.

The script reports successful chunk writes. Atlas embedding generation and index synchronization happen asynchronously, so wait for the Atlas index to become `READY` before testing semantic search.

## 7. Start the backend

```powershell
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## 8. Test semantic search

```http
POST /api/search
Content-Type: application/json

{
  "question": "How can I investigate a long-running scheduled process?",
  "top_k": 5
}
```

The backend passes the plain-text query to `$vectorSearch`. Atlas generates the query embedding using the model configured in the index and returns the matching chunks.

The response retains `query`, `total`, and `results`. Each result includes `chunk_id`, `content`, `metadata`, and `score`. The legacy `distance` key is retained as `null` because Atlas returns a similarity score rather than Chroma's cosine distance.

## 9. Test RAG chat

```http
POST /api/chat
Content-Type: application/json

{
  "question": "What is the difference between functional security and data security in Oracle Fusion?",
  "top_k": 5
}
```

The flow remains:

1. Retrieve relevant chunks using Atlas Vector Search.
2. Build a document context.
3. Send the context and question to the Copilot SDK.
4. Return the answer and source documents.
5. Save chat history in MongoDB.

## API endpoints

- `GET /`
- `GET /health`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `POST /api/indexing/run`
- `POST /api/search`
- `POST /api/chat`

The existing route paths and request fields are retained.

## Render deployment

Set these environment variables in the Render backend service:

```env
MONGODB_URI=<your-rotated-atlas-connection-string>
MONGODB_DATABASE=documind
METADATA_COLLECTION=document_metadata
BLOB_COLLECTION=document_blobs
INDEX_COLLECTION=document_index_status
CHUNKS_COLLECTION=document_chunks
VECTOR_SEARCH_INDEX=documind_chunks_auto
VOYAGE_MODEL=voyage-4
CORS_ORIGIN=https://your-frontend.onrender.com
COPILOT_GITHUB_TOKEN=<your-supported-copilot-credential>
COPILOT_MODEL=auto
```

Use the actual frontend origin. Do not include quotes or a trailing slash unless it is part of the origin.

The backend no longer needs a ChromaDB persistent disk or local embedding model. Document extraction and Copilot SDK still run in the backend, so monitor Render memory after deployment.

## Migration safety and cleanup

Do not delete old ChromaDB data until all of these checks pass:

- Every active document has a completed Atlas chunk-indexing record.
- Atlas Vector Search index is `READY`.
- `/api/search` returns relevant chunks.
- `/api/chat` returns a grounded answer and correct source titles.
- New indexing runs add chunks and can be searched after Atlas synchronization.

Once validated, the old ChromaDB directory can be archived or deleted from the old environment. It is not used by this updated backend.

## Notes

- Scanned PDFs still need OCR; this project reports empty extracted text rather than pretending OCR succeeded.
- Indexing status `completed` means chunks have been written to MongoDB. Automated embedding/index synchronization is asynchronous; the Atlas index must be `READY` before searches can return the new chunks.
- Protect indexing and upload endpoints with authentication before exposing them publicly.
- Apply file-size limits and rate limits before production use.


## Low-memory Render deployment notes

For a small Render instance, use one Uvicorn worker and limit concurrent connections. In Render > Settings > Start Command, use:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 5 --timeout-keep-alive 5
```

Keep `WEB_CONCURRENCY=1` if configured. The backend defers Copilot SDK and document-format imports until those features are used, limits the RAG prompt context to 12,000 characters, serializes Copilot generations, and uses a small MongoDB connection pool. `uvicorn` is installed without optional standard extras.

These are memory optimizations, not a guarantee that every workload fits within 512 MB. The Copilot runtime can still exceed a small instance's memory limit. Monitor Render Metrics and Events while testing. Avoid bulk document re-indexing on the web instance; the existing Atlas chunks should not be re-indexed just to deploy these optimizations.
