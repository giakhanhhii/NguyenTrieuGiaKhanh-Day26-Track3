"""SSE transport variant of the postgres-mcp server with Bearer token auth.

Run:
    python server_sse.py          # default port 8000
    SSE_PORT=9000 python server_sse.py

Connect (MCP Inspector or any SSE client):
    URL:    http://localhost:8000/sse
    Header: Authorization: Bearer <SSE_AUTH_TOKEN from .env>
"""
import os
import sys
import json
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

import uvicorn

# Import the configured mcp instance (tools + resource already registered)
from server import mcp, init_db


class BearerAuthMiddleware:
    """Pure ASGI middleware — works correctly with SSE streaming responses."""

    def __init__(self, app, token: str):
        self.app = app
        self._token = token

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and self._token:
            headers = {k.lower(): v for k, v in scope.get("headers", [])}
            auth = headers.get(b"authorization", b"").decode()
            if auth != f"Bearer {self._token}":
                body = json.dumps({
                    "error": "Unauthorized",
                    "hint": "Set Authorization: Bearer <SSE_AUTH_TOKEN>",
                }).encode()
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        [b"content-type", b"application/json"],
                        [b"content-length", str(len(body)).encode()],
                    ],
                })
                await send({"type": "http.response.body", "body": body})
                return

        await self.app(scope, receive, send)


if __name__ == "__main__":
    token = os.environ.get("SSE_AUTH_TOKEN", "")
    host = os.environ.get("SSE_HOST", "0.0.0.0")
    port = int(os.environ.get("SSE_PORT", "8000"))

    try:
        init_db()
    except Exception as e:
        print(f"[postgres-mcp SSE] WARNING: DB init failed: {e}", file=sys.stderr)

    app = BearerAuthMiddleware(mcp.sse_app(), token=token)

    auth_status = f"Bearer token: '{token[:6]}…'" if token else "NO AUTH (set SSE_AUTH_TOKEN)"
    print(f"[postgres-mcp SSE] Listening on http://{host}:{port}/sse — {auth_status}")
    uvicorn.run(app, host=host, port=port)
