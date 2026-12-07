"""Bring the committed vector index up to date after editing backend/data/handbook/ (Dec 2026).

Does what the server does at start-up, once, on the repository's index, so production starts with nothing to embed:
  1. re-embeds every handbook file whose current version is not in the index (old chunks are retired);
  2. removes chunks the start-up fee clean-up would remove (retired fee policy);
  3. checks the result the way tests/test_handbook_index_current.py does.

Needs a Gemini key (GEMINI_API_KEY) and a PostgreSQL database with the migrations applied (DATABASE_URL); a local
throwaway database is fine: only the vector index is committed. Usage, from backend/:
    alembic upgrade head
    python scripts/rebuild_handbook_index.py
    git add chroma_data/chroma.sqlite3 chroma_data/handbook.sha256
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def main() -> int:
    from app.config import settings
    from app.db.chroma import get_chroma_client, persist_dir, run_chroma
    from app.services import auto_seed
    from app.services.rag_service import COLLECTION_NAME

    print(f"Index: {persist_dir()}")
    refreshed = await auto_seed.refresh_handbook_if_changed()
    print("Handbook re-embedded." if refreshed else "Handbook already current in the index (or re-index failed: see log).")
    removed = await auto_seed.retire_obsolete_fee_knowledge()
    print(f"Obsolete fee chunks removed: {removed}")

    collection = await run_chroma(get_chroma_client().get_collection, COLLECTION_NAME)
    problem = await run_chroma(auto_seed.handbook_index_problem, collection, settings.DATA_DIR / "handbook")
    marker = auto_seed._fingerprint_file()
    marker_ok = marker.exists() and marker.read_text(encoding="utf-8").strip() == \
        auto_seed._handbook_fingerprint(settings.DATA_DIR / "handbook")
    if problem or not marker_ok:
        print(f"NOT current: {problem or ''} (fingerprint ok={marker_ok})")
        return 1
    print(f"OK: {await run_chroma(collection.count)} chunks; commit chroma_data/chroma.sqlite3 and handbook.sha256")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
