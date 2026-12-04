"""ChromaDB client provider supporting both HTTP and persistent storage."""

import asyncio
import threading
from pathlib import Path

import chromadb
from app.config import settings

_client = None
_chroma_thread_lock = threading.RLock()


def chroma_lock() -> threading.RLock:
    """Process-wide re-entrant lock protecting ChromaDB PersistentClient (SQLite + hnswlib)."""
    return _chroma_thread_lock


async def run_chroma(fn, *args, **kwargs):
    """Run a blocking ChromaDB call in a worker thread serialized by _chroma_thread_lock."""
    def _locked():
        with _chroma_thread_lock:
            return fn(*args, **kwargs)

    return await asyncio.to_thread(_locked)


def persist_dir() -> Path:
    """The Chroma directory every index read, write and the handbook fingerprint use.

    An explicit absolute CHROMA_PERSIST_DIR (a mounted volume, e.g. /data/chroma_data) is always used as given, even
    when the repository's bundled backend/chroma_data also exists under the same name (Dec 2026 audit, finding 11:
    the bundled copy used to win, so the volume was ignored). A relative path keeps the old lookup, which finds the
    bundled index from any working directory.
    """
    target = settings.CHROMA_PERSIST_DIR or "./chroma_data"
    target_path = Path(target).expanduser()
    if target_path.is_absolute():
        return target_path
    name = target_path.name

    here = Path(__file__).resolve().parent
    app_dir = here.parent
    backend_dir = app_dir.parent
    repo_dir = backend_dir.parent

    candidates = [
        backend_dir / name,
        repo_dir / name,
        repo_dir / "backend" / name,
        Path.cwd() / target_path,
        Path.cwd() / "backend" / target_path,
        settings.PROJECT_ROOT / name,
        settings.PROJECT_ROOT / "backend" / name,
    ]

    for cand in candidates:
        sqlite_file = cand / "chroma.sqlite3"
        if sqlite_file.exists() and sqlite_file.stat().st_size > 1000:
            return cand

    return backend_dir / name if (backend_dir / name).exists() else Path.cwd() / target_path


_find_chroma_persist_dir = persist_dir   # old name, kept for callers


def get_chroma_client():
    """Return persistent or HTTP ChromaDB client depending on configuration."""
    global _client
    if _client is not None:
        return _client
    if settings.CHROMA_PERSIST_DIR:
        persist_path = persist_dir()
        persist_path.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(persist_path))
    else:
        _client = chromadb.HttpClient(
            host=settings.CHROMA_HOST,
            port=settings.CHROMA_PORT,
        )
    return _client
