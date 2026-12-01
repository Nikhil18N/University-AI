"""The real backend for the release browser journey (frontend/e2e/release), with the language model replaced.

Runs app.main exactly as in production (routes, fee engine, journey flows, persistence, production-default chat
settings) on DISPOSABLE services: the DATABASE_URL and REDIS_URL given by the caller (a fresh test database and a
throwaway Redis database), and a temporary copy of the bundled vector index (the repository copy is never written).
Every model call gets a fixed, harmless sentence, so nothing leaves the machine and nothing is paid for.

    DATABASE_URL=... REDIS_URL=redis://localhost:6379/13 python tests/e2e/release_server.py   (from backend/)
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

if not os.environ.get("DATABASE_URL") or not os.environ.get("REDIS_URL"):
    sys.exit("release_server: set DATABASE_URL (a fresh test database) and REDIS_URL (a throwaway Redis database)")

_index = Path(tempfile.mkdtemp(prefix="sru-e2e-chroma-")) / "chroma_data"
shutil.copytree(BACKEND / "chroma_data", _index)
os.environ["CHROMA_PERSIST_DIR"] = str(_index)           # absolute: used as given (app/db/chroma.persist_dir)
os.environ.setdefault("GEMINI_API_KEY", "e2e-placeholder-not-a-key")
os.environ.setdefault("ADMIN_API_KEY", "e2e-admin-key-not-for-production")
os.environ.setdefault("CORS_ORIGINS", os.environ.get("E2E_WEB_ORIGIN", "http://localhost:4175"))

from google.genai import types  # noqa: E402

from app.sru_agent import agent  # noqa: E402


class FakeModel:
    """Stands in for Gemini: a short reply for any call (fee figures always come from the fee engine)."""

    def __init__(self):
        self.aio = self
        self.models = self

    async def generate_content(self, model, contents, config):
        return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(
            role="model", parts=[types.Part.from_text(text="Happy to help with that. What would you like to know next?")]))])


_fake = FakeModel()
agent.get_client = lambda *a, **k: _fake
agent.config.GEMINI_API_KEYS = []
agent._ring.next_key = lambda: None

if __name__ == "__main__":
    import uvicorn

    from app.main import app
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("E2E_API_PORT", "8099")), log_level="warning")
