# DocuMind AI — separate GitHub Copilot runtime (Render + Docker)

This adds a dedicated Render **Private Service** for the Copilot runtime. The existing FastAPI API remains the public service and continues to own MongoDB Atlas/Voyage AI retrieval, document APIs, chat API, chat history, and response formatting. The React frontend does not call the runtime directly.

## Architecture

React -> existing FastAPI (`POST /api/chat`) -> MongoDB Atlas Vector Search -> RAG prompt -> private TCP connection -> Copilot runtime -> answer -> existing FastAPI response.

The Copilot runtime is a separate process/container. The FastAPI SDK client uses `RuntimeConnection.for_tcp`; it does not launch a local runtime. GitHub token is configured only on the private runtime service.

## Compatibility

The runtime image installs `microsoft-copilot-sdk==2.0.4` and uses that SDK's `python -m copilot download-runtime` command to obtain the matching runtime artifact. Keep the SDK version in `backend/requirements.txt` pinned to the same version. If you change the SDK version, rebuild both services together and verify the runtime handshake.

## 1. Generate one shared connection secret

PowerShell:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the output somewhere safe. Do not commit it or put it in the frontend.

## 2. Deploy the private runtime service

In Render, create a Blueprint using `render.copilot-runtime.yaml`, or create a service manually:

- Service type: **Private Service** (not Public Web Service, not Background Worker)
- Runtime: Docker
- Dockerfile path: `copilot-runtime/Dockerfile`
- Docker context: `copilot-runtime`
- Region: same region as the existing FastAPI service
- Plan: a plan that supports private-service inbound networking; the Blueprint uses Starter
- Port: 4321 (TCP)

Set these service environment variables:

- `COPILOT_CONNECTION_TOKEN`: the generated shared secret
- `COPILOT_GITHUB_TOKEN`: the GitHub token used by Copilot runtime
- `COPILOT_RUNTIME_PORT`: `4321`
- `COPILOT_SESSION_IDLE_TIMEOUT`: `900`

The runtime binds to `0.0.0.0:4321`. It must not have a public URL. Do not expose port 4321 publicly.

## 3. Configure the existing FastAPI service

In the existing backend Render service, add:

- `COPILOT_RUNTIME_ADDRESS`: the runtime service's **Internal Address**, formatted `hostname:4321`, with no `tcp://`, `http://`, or `https://` prefix
- `COPILOT_RUNTIME_CONNECTION_TOKEN`: exactly the same secret as `COPILOT_CONNECTION_TOKEN` on the runtime service
- `COPILOT_MODEL`: your existing supported model setting (for example `auto`)

Remove `COPILOT_GITHUB_TOKEN` from the FastAPI service. The GitHub token belongs only on the runtime service. Keep existing `MONGODB_URI`, `MONGODB_DATABASE`, `CORS_ORIGIN`, and other application settings unchanged.

Both services must be in the same Render workspace and region. Use the Internal Address shown in the runtime service's Connect panel. Render private networking uses internal hostnames and supports TCP protocols.

## 4. Deploy the updated API code

The ZIP includes these changes:

- `backend/app/config.py`: remote runtime address and connection-token settings
- `backend/app/services/llm_service.py`: connects to remote runtime via TCP
- `backend/.env.example`: documents the new environment variables
- `copilot-runtime/`: Docker image and startup script
- `render.copilot-runtime.yaml`: optional Blueprint for the private service

Keep the existing FastAPI start command (one worker is recommended for the 512 MB API service):

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 5 --timeout-keep-alive 5
```

## 5. Test in order

1. Runtime service logs show the runtime listening on `0.0.0.0:4321` and no authentication/configuration error.
2. FastAPI `/health` returns healthy MongoDB and Atlas vector store.
3. FastAPI logs show `CHAT: vector search completed; retrieved_chunks=...`.
4. Then the remote Copilot request should complete and `/api/chat` should retain its existing JSON response shape: `answer`, `sources`, `retrieved_chunks`.

If TCP connection fails, check the Internal Address, matching secret, same workspace/region, private service status, and port 4321. If the runtime rejects the connection, verify the connection token is identical and both services were rebuilt/deployed with the same SDK/runtime version.

## Security notes

- The standalone runtime speaks plaintext JSON-RPC over TCP, not TLS. Keep it on Render's private network only; do not create a public URL or public port mapping.
- The connection token authenticates clients but does not encrypt traffic. Private networking is required.
- Never put either token in React/Vite variables, source control, Docker build arguments, or logs.
- This is a shared service-level GitHub credential. Ensure the token/account is authorized for the intended Copilot use and monitor usage/quotas.

## Important resource note

This moves the Copilot runtime's memory use out of the 512 MB FastAPI service; it does not make the runtime memory-free. The private runtime service has its own memory allocation and must be sized to remain stable. The FastAPI service still needs memory for Python, document extraction, MongoDB operations, and request handling.
