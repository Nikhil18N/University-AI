"""Finding 2 (Dec 2026 audit): the test setup ran FLUSHDB on the app's configured Redis.

Proof: a sentinel key in a developer's normal Redis database (REDIS_URL) survives real pytest runs of a test that
writes agent memory, with and without a disposable TEST_REDIS_URL; and a TEST_REDIS_URL that holds other data and no
test marker is refused without being touched. Needs a reachable Redis server (CI has one); skipped otherwise.
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
SERVER = os.environ.get("SRU_SENTINEL_REDIS_SERVER", "redis://localhost:6379")
DEV_DB, TEST_DB = 0, 14                      # the developer's app database and a disposable one
TARGET = "tests/test_v419_audit_fixes.py::test_eligibility_check_keeps_a_finished_evaluation"


def _run(coro):
    return asyncio.run(coro)


async def _redis(db: int):
    import redis.asyncio as aioredis
    return aioredis.from_url(f"{SERVER}/{db}", decode_responses=True)


async def _ping() -> bool:
    try:
        r = await _redis(DEV_DB)
        ok = await r.ping()
        await r.aclose()
        return bool(ok)
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _run(_ping()), reason=f"no Redis server at {SERVER}")


async def _set(db: int, key: str, value: str):
    r = await _redis(db)
    await r.set(key, value)
    await r.aclose()


async def _get(db: int, key: str):
    r = await _redis(db)
    v = await r.get(key)
    await r.aclose()
    return v


async def _delete(db: int, *keys: str):
    r = await _redis(db)
    await r.delete(*keys)
    await r.aclose()


def _pytest(env_extra: dict) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("TEST_REDIS_URL", "REDIS_URL")}
    env.update(env_extra)
    env.setdefault("GEMINI_API_KEY", "ci-dummy-gemini-key")
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", TARGET],
                          cwd=BACKEND, env=env, capture_output=True, text=True, timeout=600)


@pytest.fixture
def sentinel():
    key = f"sru-dev-sentinel:{uuid.uuid4().hex}"
    _run(_set(DEV_DB, key, "keep-me"))
    yield key
    _run(_delete(DEV_DB, key))


def test_app_redis_survives_a_run_without_test_redis(sentinel):
    res = _pytest({"REDIS_URL": f"{SERVER}/{DEV_DB}"})                       # a normal developer setup
    assert res.returncode == 0, res.stdout[-800:] + res.stderr[-800:]
    assert _run(_get(DEV_DB, sentinel)) == "keep-me"


def test_app_redis_survives_a_run_with_a_disposable_test_redis(sentinel):
    _run(_delete(TEST_DB, "sru-test:disposable-redis"))                       # starts empty: accepted as disposable
    res = _pytest({"REDIS_URL": f"{SERVER}/{DEV_DB}", "TEST_REDIS_URL": f"{SERVER}/{TEST_DB}"})
    assert res.returncode == 0, res.stdout[-800:] + res.stderr[-800:]
    assert _run(_get(DEV_DB, sentinel)) == "keep-me"
    assert _run(_get(TEST_DB, "sru-test:disposable-redis")) == "1"           # the disposable one was used


def test_a_test_redis_with_other_data_is_refused_and_untouched(sentinel):
    # pointing TEST_REDIS_URL at the developer's database by mistake: refused, nothing cleared
    res = _pytest({"REDIS_URL": f"{SERVER}/{DEV_DB}", "TEST_REDIS_URL": f"{SERVER}/{DEV_DB}"})
    assert res.returncode != 0
    assert "not a disposable test database" in (res.stdout + res.stderr)
    assert _run(_get(DEV_DB, sentinel)) == "keep-me"
