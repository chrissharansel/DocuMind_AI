# DocuMind AI — Free Render Copilot HTTPS deployment

This deployment keeps the existing React frontend, FastAPI routes, MongoDB Atlas metadata/blob storage, Atlas Vector Search and Voyage AI retrieval. Only answer generation moves to a separate Docker-based Render **Free Web Service**.

## Architecture

- React frontend → existing FastAPI backend
- FastAPI → MongoDB Atlas / Atlas Vector Search (unchanged)
- FastAPI → Copilot bridge over HTTPS (`POST /generate`)
- Copilot bridge → GitHub Copilot SDK in-process runtime

The GitHub Copilot token is stored only on the Copilot bridge service. A separate random bearer secret is stored on both services to authenticate FastAPI-to-bridge requests. TLS is terminated by Render.

## 1. Deploy the Copilot bridge

Push this project to GitHub. In Render choose **New + → Blueprint** and select the repository, or create a Web Service manually:

- Runtime: Docker
- Dockerfile path: `./copilot-runtime/Dockerfile`
- Docker context: `./copilot-runtime`
- Plan: Free
- Health check path: `/health`
- Do not set a public GitHub token in frontend variables.

If using the Blueprint, change `region: singapore` in `render.copilot-runtime.yaml` if you want it in another supported region. Region does not affect HTTPS connectivity.

Set these environment variables on `documind-copilot-runtime`:

- `COPILOT_GITHUB_TOKEN`: your authorized GitHub Copilot token
- `COPILOT_RUNTIME_API_TOKEN`: a long random secret generated locally
- `COPILOT_MODEL`: `auto`

Generate the shared secret in PowerShell:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Save the output securely. Use the exact same value in the two services. Never commit it to GitHub.

After deploy, copy the bridge's public URL, for example `https://documind-copilot-runtime.onrender.com`. Confirm `https://YOUR-COPILOT-SERVICE.onrender.com/health` returns `{"status":"ok",...}`.

## 2. Configure the existing FastAPI service

Add these environment variables to the existing backend service:

- `COPILOT_RUNTIME_URL`: the Copilot bridge public HTTPS URL (no trailing slash)
- `COPILOT_RUNTIME_API_TOKEN`: the same secret configured on the bridge
- `COPILOT_MODEL`: `auto`

Keep the existing MongoDB, Atlas index, Voyage AI and CORS variables unchanged. Remove obsolete `COPILOT_RUNTIME_ADDRESS`, `COPILOT_RUNTIME_CONNECTION_TOKEN`, and any `COPILOT_GITHUB_TOKEN` from the FastAPI service. The GitHub token belongs only on the Copilot bridge.

Redeploy the FastAPI service. Keep the existing start command and frontend configuration unchanged.

## 3. Test

1. Open the bridge `/health` URL. It should return HTTP 200.
2. Open the existing backend `/health` URL. MongoDB and vector store should remain connected.
3. Ask a question whose answer exists in one of the indexed documents.
4. If chat fails, inspect both Render services' logs. A bridge `401` means the shared bearer secrets differ. A bridge `502` means Copilot SDK generation failed; inspect bridge logs and verify the GitHub Copilot token/account entitlement.

## Free-tier and memory limitations

- Render Free Web Services spin down after 15 minutes without inbound traffic and may take about a minute to wake.
- Render may restart free services at any time; free services have ephemeral filesystems.
- Each service has its own 512 MB memory limit. Separating the bridge prevents Copilot SDK memory use from being charged against the FastAPI instance, but the Copilot bridge itself can still exceed 512 MB and restart. This cannot be guaranteed without a real deployment/load test; if it OOMs, the Copilot runtime cannot be made reliable on that free instance size.
- The FastAPI backend no longer imports or hosts the Copilot SDK, reducing its memory footprint.

This is intended for a hobby/demo deployment, not production availability guarantees.


### Copilot SDK storage configuration

The HTTPS bridge uses `CopilotClient(mode="empty")` with an explicit
`COPILOT_BASE_DIRECTORY` (`/tmp/documind-copilot-state`). Render's free
filesystem is ephemeral, so this directory is temporary. DocuMind chat
history remains stored in MongoDB Atlas; Copilot session state is not
intended to be durable across service restarts.
