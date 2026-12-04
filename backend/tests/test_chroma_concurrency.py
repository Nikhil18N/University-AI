"""Tests for ChromaDB thread serialization and non-hanging health check."""
import asyncio
import time

import pytest

from app.db.chroma import run_chroma


@pytest.mark.asyncio
async def test_run_chroma_serializes_concurrent_calls():
    active = 0
    max_active = 0

    def _work(idx: int) -> int:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        time.sleep(0.02)
        active -= 1
        return idx

    results = await asyncio.gather(*(run_chroma(_work, i) for i in range(6)))
    assert results == [0, 1, 2, 3, 4, 5]
    assert max_active == 1
