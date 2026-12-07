"""Revoked session and conversation IDs (Dec 2026).

A session ID is the only key to a student's chat data: the widget keeps it in the browser, and the API returns that
student's name, programme, board, marks and conversations to anyone who sends it. Real conversation exports were
committed to this public repository in November 2026. They were removed on 1 Dec 2026 but stay readable in the git
history, so every ID in them is public.

The API refuses those IDs with HTTP 410 and ``{"code": "session_revoked"}``; the widget then starts a new session
(frontend/src/utils/revokedSession.ts). Only SHA-256 hashes of the IDs are stored
(data/security/revoked_id_hashes.txt, built by scripts/build_revoked_id_list.py).

The check runs as middleware, before any route, so it covers every way a request carries an ID:
* ``session_id`` / ``conversation_id`` in the query string or a JSON body,
* the ``X-Session-Id`` header,
* conversation IDs in the path (``/api/v1/conversations/{id}``, ``/api/v1/shared/{id}`` and the memory routes).
Admin routes (``/api/v1/admin``, which need the admin key) are not checked, so the admin console still shows those
conversations.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, unquote

from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

HASH_FILE = Path(__file__).resolve().parent.parent / "data" / "security" / "revoked_id_hashes.txt"

REVOKED_CODE = "session_revoked"
REVOKED_DETAIL = "This chat has expired. Please start a new chat."

_ID_KEYS = ("session_id", "conversation_id")
_PATH_ID_RE = re.compile(
    r"^/api/v1/(?:conversations|shared|memory/pending-tasks|memory/conversations)/([^/]+)"
)
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_MAX_BODY = 256 * 1024   # larger bodies are refused by BodySizeLimitMiddleware anyway


def hash_id(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()


@lru_cache(maxsize=1)
def revoked_hashes() -> frozenset[str]:
    try:
        lines = HASH_FILE.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        logger.warning("Revoked-ID list %s not found; no IDs are refused.", HASH_FILE)
        return frozenset()
    return frozenset(line.strip() for line in lines if _HEX64_RE.match(line.strip()))


def is_revoked(value: object) -> bool:
    if not isinstance(value, str) or not value or len(value) > 128:
        return False
    hashes = revoked_hashes()
    return bool(hashes) and hash_id(value) in hashes


def _json_ids(body: bytes) -> list[str]:
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return []
    if not isinstance(data, dict):
        return []
    return [v for k in _ID_KEYS if isinstance(v := data.get(k), str)]


class RevokedIdMiddleware:
    """Refuse requests that carry a revoked session or conversation ID (HTTP 410, code ``session_revoked``).

    Add it inside CORSMiddleware so the 410 carries CORS headers and the widget can read it.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "") if scope.get("type") == "http" else ""
        if not path.startswith("/api/") or path.startswith("/api/v1/admin") or not revoked_hashes():
            await self.app(scope, receive, send)
            return

        if self._in_path_query_or_header(scope, path):
            await self._refuse(scope, receive, send)
            return

        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        content_type = headers.get(b"content-type", b"").decode("latin-1").lower()
        try:
            length = int(headers.get(b"content-length", b"") or -1)
        except ValueError:
            length = -1
        if scope.get("method") not in ("POST", "PUT", "PATCH", "DELETE") or "json" not in content_type \
                or not 0 < length <= _MAX_BODY:
            await self.app(scope, receive, send)
            return

        # Read the JSON body, check it, then hand the same messages on to the app.
        messages: list[dict] = []
        body = b""
        while True:
            message = await receive()
            messages.append(message)
            if message["type"] != "http.request":
                break
            body += message.get("body", b"")
            if not message.get("more_body", False):
                break
        if any(is_revoked(v) for v in _json_ids(body)):
            await self._refuse(scope, receive, send)
            return

        async def replay():
            return messages.pop(0) if messages else await receive()

        await self.app(scope, replay, send)

    @staticmethod
    def _in_path_query_or_header(scope, path: str) -> bool:
        match = _PATH_ID_RE.match(path)
        if match and is_revoked(unquote(match.group(1))):
            return True
        query = parse_qs(scope.get("query_string", b"").decode("latin-1"))
        if any(is_revoked(v) for key in _ID_KEYS for v in query.get(key, [])):
            return True
        return any(name.lower() == b"x-session-id" and is_revoked(value.decode("latin-1"))
                   for name, value in scope.get("headers", []))

    @staticmethod
    async def _refuse(scope, receive, send):
        logger.info("Refused a revoked session/conversation ID on %s %s", scope.get("method"), scope.get("path"))
        response = JSONResponse(status_code=410, content={"detail": REVOKED_DETAIL, "code": REVOKED_CODE})
        await response(scope, receive, send)
