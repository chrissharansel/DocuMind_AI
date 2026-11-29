"""Small authenticated HTTPS-facing bridge to the GitHub Copilot SDK.

Render terminates TLS in front of this HTTP server. Only /health is public;
/generate requires a bearer token shared with the FastAPI backend.
"""
import asyncio
import hmac
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("documind-copilot-runtime")
MAX_BODY_BYTES = 32_000
_GENERATION_LOCK = Lock()


def _json(handler, status: int, payload: dict) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


async def _generate(prompt: str) -> str:
    from copilot import CopilotClient, RuntimeConnection

    github_token = os.getenv("COPILOT_GITHUB_TOKEN", "").strip()
    if not github_token:
        raise RuntimeError("COPILOT_GITHUB_TOKEN is not configured")

    # Empty mode requires an explicit storage location. Render's filesystem is
    # ephemeral, which is acceptable here because each request creates a fresh
    # session and DocuMind stores chat history separately in MongoDB.
    base_directory = os.getenv("COPILOT_BASE_DIRECTORY", "/tmp/documind-copilot-state")
    os.makedirs(base_directory, exist_ok=True)

    client = CopilotClient(
        mode="empty",
        runtime=RuntimeConnection.for_default(base_directory=base_directory),
        github={"token": github_token},
    )
    async with client:
        async with await client.create_session(
            model=os.getenv("COPILOT_MODEL", "auto"),
            tools={"available_tools": []},
        ) as session:
            response = await session.send_and_wait(prompt)

    answer = getattr(getattr(response, "data", None), "content", None)
    if not answer or not answer.strip():
        raise RuntimeError("Copilot returned an empty response")
    return answer.strip()


class Handler(BaseHTTPRequestHandler):
    server_version = "DocuMindCopilotBridge/1.0"

    def log_message(self, fmt, *args):
        logger.info("%s - %s", self.client_address[0], fmt % args)

    def do_GET(self):
        if self.path == "/health":
            _json(self, 200, {"status": "ok", "service": "copilot-runtime-bridge"})
        else:
            _json(self, 404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/generate":
            _json(self, 404, {"error": "not_found"})
            return

        expected = os.getenv("COPILOT_RUNTIME_API_TOKEN", "").strip()
        supplied = self.headers.get("Authorization", "")
        if not expected or not hmac.compare_digest(supplied, f"Bearer {expected}"):
            _json(self, 401, {"error": "unauthorized"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            _json(self, 400, {"error": "invalid_content_length"})
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            _json(self, 413, {"error": "request_body_too_large_or_empty"})
            return

        try:
            payload = json.loads(self.rfile.read(length))
            prompt = payload.get("prompt", "") if isinstance(payload, dict) else ""
            if not isinstance(prompt, str) or not prompt.strip():
                _json(self, 400, {"error": "prompt_required"})
                return
            if len(prompt) > 28_000:
                _json(self, 413, {"error": "prompt_too_large"})
                return
            # Keep one Copilot session active at a time to limit peak memory.
            with _GENERATION_LOCK:
                answer = asyncio.run(_generate(prompt))
            _json(self, 200, {"answer": answer})
        except Exception:
            logger.exception("Copilot generation failed")
            _json(self, 502, {"error": "generation_failed", "message": "Copilot generation failed; inspect runtime logs."})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
