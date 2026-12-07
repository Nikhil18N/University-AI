"""Revoked session and conversation IDs (Dec 2026, app/revoked_ids.py).

IDs from the real conversation exports in the public git history are refused with HTTP 410 everywhere a request
can carry them, so a leaked ID no longer shows a student's name, programme or marks. Tests use synthetic IDs added to
the revoked set for the test; the real IDs are never used.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient

from app import revoked_ids
from app.revoked_ids import REVOKED_CODE, RevokedIdMiddleware, hash_id

REVOKED = "revokedtestsession-0001"          # synthetic, matches the session-ID pattern
REVOKED_CONV = "6f0c1a52-9b7e-4c3d-8a21-000000000410"
FRESH = "freshtestsession-0002"
BACKEND = Path(__file__).resolve().parent.parent


@pytest.fixture
def revoked(monkeypatch):
    hashes = frozenset({hash_id(REVOKED), hash_id(REVOKED_CONV)})
    monkeypatch.setattr(revoked_ids, "revoked_hashes", lambda: hashes)
    return hashes


def _echo_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RevokedIdMiddleware)

    @app.api_route("/api/v1/{path:path}", methods=["GET", "POST", "DELETE"])
    async def echo(path: str, request: Request):
        return {"path": path, "body": (await request.body()).decode()}

    return app


async def _call(app, method, url, **kw):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await client.request(method, url, **kw)


# ---- the committed list ------------------------------------------------------------------------------------------

def test_the_committed_list_holds_only_hashes_and_is_loaded():
    lines = [ln for ln in revoked_ids.HASH_FILE.read_text().splitlines() if ln and not ln.startswith("#")]
    assert lines and all(re.fullmatch(r"[0-9a-f]{64}", ln) for ln in lines)
    assert revoked_ids.revoked_hashes() == frozenset(lines)
    # no raw IDs: nothing that looks like a UUID or a session ID is stored next to the hashes
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-", revoked_ids.HASH_FILE.read_text())


def test_the_committed_list_matches_the_git_history():
    """Rebuilding from the history gives the committed file (skipped in a shallow clone without that history)."""
    has_history = subprocess.run(
        ["git", "log", "--all", "--format=%h", "--", "evaluation/all_conversations_raw.json"],
        cwd=BACKEND.parent, capture_output=True, text=True,
    ).stdout.strip()
    if not has_history:
        pytest.skip("git history with the removed exports is not available (shallow clone)")
    out = subprocess.run(["python", "scripts/build_revoked_id_list.py", "--check"], cwd=BACKEND,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_is_revoked_ignores_case_and_odd_values(revoked):
    assert revoked_ids.is_revoked(REVOKED) and revoked_ids.is_revoked(REVOKED.upper())
    assert revoked_ids.is_revoked(REVOKED_CONV.upper())
    assert not revoked_ids.is_revoked(FRESH)
    for odd in (None, "", 123, {"x": 1}, "a" * 500):
        assert not revoked_ids.is_revoked(odd)


# ---- every way a request carries an ID ---------------------------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize("method,url,kw", [
    ("GET", f"/api/v1/agent/profile?session_id={REVOKED}", {}),
    ("GET", f"/api/v1/agent/recovery-context?session_id={REVOKED}", {}),
    ("GET", "/api/v1/conversations", {"headers": {"X-Session-Id": REVOKED}}),
    ("GET", f"/api/v1/conversations/{REVOKED_CONV}", {"headers": {"X-Session-Id": FRESH}}),
    ("GET", f"/api/v1/shared/{REVOKED_CONV}", {}),
    ("DELETE", f"/api/v1/memory/pending-tasks/{REVOKED_CONV}", {}),
    ("GET", f"/api/v1/memory/conversations/{REVOKED_CONV}/summary", {}),
    ("POST", "/api/v1/agent/stream", {"json": {"session_id": REVOKED, "message": "hi"}}),
    ("POST", "/api/v1/agent/stream", {"json": {"session_id": FRESH, "conversation_id": REVOKED_CONV}}),
    ("POST", "/api/v1/agent/reset-session", {"json": {"session_id": REVOKED.upper()}}),
])
async def test_a_revoked_id_is_refused_with_410(revoked, method, url, kw):
    res = await _call(_echo_app(), method, url, **kw)
    assert res.status_code == 410
    assert res.json()["code"] == REVOKED_CODE and "new chat" in res.json()["detail"]


@pytest.mark.asyncio
async def test_other_ids_pass_and_the_body_reaches_the_route_unchanged(revoked):
    app = _echo_app()
    body = '{"session_id": "%s", "message": "Tell me about hostels"}' % FRESH
    res = await _call(app, "POST", "/api/v1/agent/stream", content=body,
                      headers={"Content-Type": "application/json"})
    assert res.status_code == 200 and res.json()["body"] == body
    res = await _call(app, "GET", f"/api/v1/agent/profile?session_id={FRESH}")
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_ids_elsewhere_in_a_path_or_in_other_fields_are_not_treated_as_sessions(revoked):
    """An image or ad ID that happens to match is not a session: only session/conversation positions count."""
    app = _echo_app()
    assert (await _call(app, "GET", f"/api/v1/agent/media/{REVOKED_CONV}")).status_code == 200
    res = await _call(app, "POST", "/api/v1/feedback", json={"message_id": REVOKED_CONV, "session_id": FRESH})
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_admin_routes_still_show_revoked_conversations(revoked):
    res = await _call(_echo_app(), "GET", f"/api/v1/admin/conversations?session_id={REVOKED}")
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_non_json_and_oversized_bodies_pass_through(revoked):
    app = _echo_app()
    res = await _call(app, "POST", "/api/v1/agent/stream", content=f"session_id={REVOKED}",
                      headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert res.status_code == 200
    big = '{"session_id": "%s", "pad": "%s"}' % (REVOKED, "x" * (300 * 1024))
    res = await _call(app, "POST", "/api/v1/agent/stream", content=big, headers={"Content-Type": "application/json"})
    assert res.status_code == 200      # the real app refuses this size with 413 (BodySizeLimitMiddleware)


@pytest.mark.asyncio
async def test_the_real_app_refuses_a_revoked_session_with_cors_headers(revoked):
    """In the app the 410 carries CORS headers, so the widget can read the code and start a new session."""
    from app.main import app

    res = await _call(app, "GET", f"/api/v1/agent/recovery-context?session_id={REVOKED}",
                      headers={"Origin": "http://localhost:5173"})
    assert res.status_code == 410 and res.json()["code"] == REVOKED_CODE
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"
