"""Finding 6 (Dec 2026 audit): a handbook refresh deleted valid documents.

It deleted every chunk whose TEXT mentioned "2025-26" / "2026-27" (any upload), and removed the old handbook before
indexing the new one, so an embedding failure part-way left the knowledge missing. Now a refresh replaces each
handbook file by source identity and version, verifies the new version, then retires the old one.

Uses a throwaway Chroma directory, synthetic handbook files with unique titles, a fake embedding provider and the
test PostgreSQL database (rows are removed at the end).
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import uuid
from datetime import datetime, timezone
from pathlib import Path

import chromadb
import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.models.document import Document, DocumentVersion
from app.providers.embedding_base import EmbeddingProvider
from app.services import ingestion_service as ingestion_mod
from app.services.ingestion_service import IngestionService

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ingest_handbook_docs.py"
spec = importlib.util.spec_from_file_location("ingest_handbook_docs_under_test", SCRIPT)
ingest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ingest)


class FakeEmbeddings(EmbeddingProvider):
    """Deterministic 8-number vectors; `fail_on_call` makes that embed() call fail like an exhausted quota."""

    def __init__(self, fail_on_call: int | None = None):
        self.calls = 0
        self.fail_on_call = fail_on_call

    @staticmethod
    def vector(text: str) -> list[float]:
        h = hashlib.sha256(text.encode()).digest()
        return [b / 255 + 0.01 for b in h[:8]]

    async def embed(self, texts):
        self.calls += 1
        if self.fail_on_call == self.calls:
            raise RuntimeError("429 RESOURCE_EXHAUSTED (simulated)")
        return [self.vector(t) for t in texts]

    async def embed_single(self, text):
        return self.vector(text)


@pytest.fixture
def env(tmp_path, monkeypatch):
    tag = uuid.uuid4().hex[:8]
    name = f"test_handbook_{tag}"
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    collection = client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})
    import app.db.chroma as chroma_mod
    monkeypatch.setattr(chroma_mod, "get_chroma_client", lambda: client)
    monkeypatch.setattr(ingestion_mod, "COLLECTION_NAME", name)
    monkeypatch.setattr(settings, "UPLOAD_DIR", tmp_path / "uploads")
    handbook = tmp_path / "handbook"
    handbook.mkdir()
    docs = [{"file": f"0{i}_synthetic_{tag}.md", "title": f"Synthetic Handbook {tag} {i}", "document_type": "handbook",
             "department": "Test", "effective_date": datetime(2027, 1, 1, tzinfo=timezone.utc)} for i in (1, 2, 3)]
    engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
    session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    yield {"collection": collection, "handbook": handbook, "docs": docs, "session": session, "tag": tag}

    async def cleanup():
        async with session() as db:
            titles = [d["title"] for d in docs]
            ids = (await db.execute(select(Document.id).where(Document.title.in_(titles)))).scalars().all()
            if ids:
                await db.execute(delete(DocumentVersion).where(DocumentVersion.document_id.in_(ids)))
                await db.execute(delete(Document).where(Document.id.in_(ids)))
                await db.commit()
        await engine.dispose()
    asyncio.run(cleanup())


def _write(env, version: str):
    for i, d in enumerate(env["docs"], 1):
        (env["handbook"] / d["file"]).write_text(
            f"# Synthetic section {i}\n\nLibrary rule {i}, edition {version}. The reading room opens at 8 AM.\n",
            encoding="utf-8")


def _refresh(env, embeddings):
    async def go():
        async with env["session"]() as db:
            return await ingest.refresh_handbook(db, env["collection"], IngestionService(embeddings),
                                                 env["handbook"], docs=env["docs"])
    return asyncio.run(go())


def _chunks(env, file: str) -> dict:
    return env["collection"].get(where={"source_file": file}, include=["documents", "metadatas"])


def _search(env, file: str, text: str) -> list[str]:
    hits = env["collection"].query(query_embeddings=[FakeEmbeddings.vector(text)], n_results=5,
                                   where={"source_file": file}, include=["documents"])
    return hits["documents"][0]


def _active(env) -> dict:
    async def go():
        async with env["session"]() as db:
            rows = (await db.execute(select(Document.title, Document.status)
                                     .where(Document.title.in_([d["title"] for d in env["docs"]])))).all()
            return [(t, s) for t, s in rows]
    return asyncio.run(go())


def test_refresh_keeps_unrelated_uploads_and_old_knowledge_through_a_failure(env):
    col = env["collection"]
    # an admin upload that mentions 2025-26 (the old refresh deleted any chunk with that text)
    col.add(ids=["unrelated-upload-0"], embeddings=[FakeEmbeddings.vector("notice")],
            documents=["Hostel fee notice for 2025-26 and 2026-27 admissions (150 acres campus)."],
            metadatas=[{"document_id": "unrelated-upload", "title": "Admin upload: fee notice"}])

    _write(env, "v1")
    first = _refresh(env, FakeEmbeddings())
    assert len(first["replaced"]) == 3 and not first["failed"]
    files = [d["file"] for d in env["docs"]]
    v1 = {f: {m["source_version"] for m in _chunks(env, f)["metadatas"]} for f in files}
    assert all(len(v) == 1 for v in v1.values())

    # the handbook changes; the embedding quota runs out on the 2nd file
    _write(env, "v2")
    failing = FakeEmbeddings(fail_on_call=2)
    with pytest.raises(ingest.HandbookRefreshError):
        _refresh(env, failing)
    a, b, c = files
    assert {m["source_version"] for m in _chunks(env, a)["metadatas"]} != v1[a]          # replaced
    assert {m["source_version"] for m in _chunks(env, b)["metadatas"]} == v1[b]          # old version kept
    assert any("edition v1" in t for t in _search(env, b, "reading room"))               # ... and searchable
    assert {m["source_version"] for m in _chunks(env, c)["metadatas"]} != v1[c]          # later files still tried
    assert col.get(ids=["unrelated-upload-0"])["ids"] == ["unrelated-upload-0"]          # never touched
    statuses = _active(env)
    assert sum(1 for t, s in statuses if s == "active") == 3                             # one active per file

    # retry with a working provider: only the failed file is embedded again; nothing is duplicated
    retry = FakeEmbeddings()
    out = _refresh(env, retry)
    assert out["replaced"] == [b] and sorted(out["unchanged"]) == sorted([a, c]) and retry.calls == 1
    for f in files:
        got = _chunks(env, f)
        assert len({m["document_id"] for m in got["metadatas"]}) == 1, f                # one version per file
        assert all("edition v2" in t for t in got["documents"]), f
    statuses = _active(env)
    assert sum(1 for t, s in statuses if s == "active") == 3
    assert sum(1 for t, s in statuses if s == "inactive") == 3                           # v1 rows kept, retired
    assert col.get(ids=["unrelated-upload-0"])["ids"] == ["unrelated-upload-0"]

    # a second retry changes nothing
    again = FakeEmbeddings()
    out = _refresh(env, again)
    assert out["replaced"] == [] and again.calls == 0
    total = col.count()
    assert total == 1 + sum(len(_chunks(env, f)["ids"]) for f in files)


def test_legacy_chunks_without_source_metadata_are_retired_by_title_not_text(env):
    col = env["collection"]
    d = env["docs"][0]
    # a chunk from the old script: no source metadata, only the handbook title
    col.add(ids=["legacy-0"], embeddings=[FakeEmbeddings.vector("legacy")], documents=["Old text, no year."],
            metadatas=[{"document_id": "legacy-doc", "title": d["title"]}])
    col.add(ids=["other-0"], embeddings=[FakeEmbeddings.vector("other")], documents=["Fees 2025-26."],
            metadatas=[{"document_id": "other-doc", "title": "Some other upload"}])
    _write(env, "v1")
    _refresh(env, FakeEmbeddings())
    assert col.get(ids=["legacy-0"])["ids"] == []
    assert col.get(ids=["other-0"])["ids"] == ["other-0"]
