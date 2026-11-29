# DocuMind AI – Oracle Document RAG Starter

This starter contains original Oracle-stack learning documents, a MongoDB data loader, a FastAPI backend, ChromaDB indexing, semantic search, and a GitHub Copilot SDK answer-generation adapter.

## Database design

- `document_metadata`: title, category, subcategory, author, description, type, tags, file format, and status.
- `document_blobs`: original file as BSON `Binary`, with filename, MIME type, size, and SHA-256 checksum.
- `document_index_status`: RAG indexing status, chunk count, model name, content hash, and errors.
- `chat_history`: question, answer, source references, session ID, timestamp.
- ChromaDB `documind_chunks`: text chunks, embeddings, and source metadata.

The metadata and file bytes are deliberately stored in separate MongoDB collections.

## 1. Configure MongoDB

Create a MongoDB Atlas cluster and database user. Add your IP to Network Access. Copy the Python connection string.

Copy `.env.example` to `.env` and set:

```env
MONGODB_URI=mongodb+srv://...
MONGODB_DATABASE=documind
```

Do not commit `.env` or share your token.

## 2. Install backend dependencies (Windows PowerShell)

```powershell
cd backend
py -3.11 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use `venv\Scripts\activate.bat` from Command Prompt.

## 3. Load sample Oracle documents into MongoDB

```powershell
python -m scripts.load_documents
```

The loader reads `data/manifest.json` and `data/documents/`. It upserts metadata into `document_metadata` and original bytes into `document_blobs`. Re-running it updates the same document IDs instead of creating duplicates.

## 4. Start the backend

```powershell
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## 5. Index documents into ChromaDB

Call:

`POST http://127.0.0.1:8000/api/indexing/run`

This reads the binary file from MongoDB, extracts text from PDF/DOCX/TXT/HTML, chunks it, generates local Sentence Transformer embeddings, and stores chunks in ChromaDB.

First embedding-model use downloads model files. It may take time and RAM.

## 6. Test semantic search

```http
POST /api/search
Content-Type: application/json

{
  "question": "How can I investigate a long-running scheduled process?",
  "top_k": 5
}
```

## 7. Configure GitHub Copilot SDK

The current official Python package is `microsoft-copilot-sdk` (imported as `copilot`). See:
https://github.com/microsoft/copilot-sdk
https://docs.github.com/en/copilot/how-tos/copilot-sdk/auth/authenticate

For a personal local development setup, the SDK can use stored credentials from an authenticated Copilot CLI session. Alternatively, configure the token in `.env` as `COPILOT_GITHUB_TOKEN` if it is a supported Copilot SDK credential. Current docs list OAuth user tokens (`gho_`), GitHub App user tokens (`ghu_`), and fine-grained PATs (`github_pat_`); classic `ghp_` PATs are not supported. A GitHub token is not automatically a Copilot inference credential. The adapter uses the current Python SDK constructor form `CopilotClient(mode="empty", github={"token": token})`, and `send_and_wait(prompt)`.

Never paste the token into source code, frontend code, or chat. If it is a classic PAT, do not try to use it for Copilot SDK authentication. Use the documented signed-in-user flow instead.

## 8. Ask a RAG question

```http
POST /api/chat
Content-Type: application/json

{
  "question": "What is the difference between functional security and data security in Oracle Fusion?",
  "top_k": 5
}
```

The API retrieves chunks first, then passes only those chunks to the Copilot SDK. The response includes source document metadata.

## API endpoints

- `GET /health`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `POST /api/indexing/run`
- `POST /api/search`
- `POST /api/chat`

## Notes and limitations

- The sample documents are original educational content, not official Oracle documentation.
- Scanned PDFs need OCR; this starter reports empty extracted text rather than pretending OCR succeeded.
- For production, move indexing to a background worker, add authentication/authorization, configure CORS, protect uploaded file size, and use a secret manager.
- Copilot SDK is an agent runtime. This app only gives it a constrained answer-generation prompt; it does not give the model document-management or shell tools.
- The Copilot SDK package/API can evolve; install from the official package and check the official Python SDK README if a method signature changes.
