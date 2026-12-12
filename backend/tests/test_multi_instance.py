"""Several server instances (docs/91): with AGENT_LOCAL_CACHE=false Redis is the copy every instance shares, two
turns of one conversation never run at once across instances, and no instance skips a database write because of
what it alone remembers writing."""
from __future__ import annotations

import asyncio
import uuid

import pytest

from app.services import agent_profile_store
from app.sru_agent import config, memory, router


@pytest.fixture
def several_instances(monkeypatch):
    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", False)
    if memory._client() is None:
        pytest.skip("needs the test Redis")


@pytest.mark.asyncio
async def test_one_process_needs_no_shared_lock(monkeypatch):
    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", True)
    monkeypatch.setattr(memory, "_client", lambda: pytest.fail("Redis must not be touched with one process"))
    async with memory.shared_lock("conv:one") as held:
        assert held is False


@pytest.mark.asyncio
async def test_shared_lock_lets_one_turn_at_a_time(several_instances):
    name, order = f"conv:{uuid.uuid4().hex}", []

    async def turn(label, hold):
        async with memory.shared_lock(name, ttl=10, wait=5) as held:
            assert held
            order.append(f"{label} start")
            await asyncio.sleep(hold)
            order.append(f"{label} end")

    first = asyncio.create_task(turn("A", 0.3))
    await asyncio.sleep(0.05)
    await asyncio.gather(first, turn("B", 0))
    assert order == ["A start", "A end", "B start", "B end"]
    assert await memory._client().get(f"sru:lock:{name}") is None   # released


@pytest.mark.asyncio
async def test_a_lock_that_ran_out_is_not_released_by_its_old_holder(several_instances):
    name = f"conv:{uuid.uuid4().hex}"
    r = memory._client()
    async with memory.shared_lock(name, ttl=0.2, wait=1) as held:
        assert held
        await asyncio.sleep(0.35)                                 # ran out: another turn takes it
        assert await r.set(f"sru:lock:{name}", "other-turn", nx=True, px=5000)
    assert await r.get(f"sru:lock:{name}") == "other-turn"         # still theirs
    await r.delete(f"sru:lock:{name}")


@pytest.mark.asyncio
async def test_the_reply_never_waits_forever_or_fails_on_the_lock(several_instances, monkeypatch):
    name = f"conv:{uuid.uuid4().hex}"
    r = memory._client()
    await r.set(f"sru:lock:{name}", "stuck", px=5000)
    async with memory.shared_lock(name, wait=0.2) as held:        # wait ran out: the turn runs anyway
        assert held is False
    assert await r.get(f"sru:lock:{name}") == "stuck"
    await r.delete(f"sru:lock:{name}")

    class Broken:
        async def set(self, *a, **k):
            raise ConnectionError("redis down")

    monkeypatch.setattr(memory, "_client", lambda: Broken())
    async with memory.shared_lock(name) as held:                   # Redis down: the turn runs anyway
        assert held is False


@pytest.mark.asyncio
async def test_conversation_turns_take_the_shared_lock(monkeypatch):
    taken = []
    real = memory.shared_lock

    def spy(name, **kw):
        taken.append(name)
        return real(name, **kw)

    monkeypatch.setattr(memory, "shared_lock", spy)
    async with router._conv_lock("conv-multi"):
        pass
    assert taken == ["conv:conv-multi"]


@pytest.mark.asyncio
async def test_conversation_state_always_reaches_the_database_with_several_instances(monkeypatch):
    saved = []

    async def saver(session_id, conversation_id, state):
        saved.append(dict(state))

    memory.set_state_store(None, saver)
    sid, cid = f"multi-{uuid.uuid4().hex[:8]}", str(uuid.uuid4())

    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", True)
    await memory.update_conversation_state(sid, cid, step="fees")
    await memory.update_conversation_state(sid, cid, step="fees")
    await memory.flush_state_writes()
    assert len(saved) == 1                       # one process: it knows the database already has this

    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", False)
    await memory.update_conversation_state(sid, cid, step="fees")
    await memory.flush_state_writes()
    assert len(saved) == 2                       # another instance may have written a newer state since


class _FakeRows:
    def scalars(self):
        return self

    def all(self):
        return []


class _FakeDb:
    def __init__(self, log):
        self.log = log

    async def __aenter__(self):
        self.log.append("open")
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, *a, **k):
        return _FakeRows()

    def add(self, row):
        pass

    async def commit(self):
        pass


@pytest.mark.asyncio
async def test_profile_save_skips_only_when_this_process_wrote_the_last_copy(monkeypatch):
    opened = []
    monkeypatch.setattr(agent_profile_store, "async_session_factory", lambda: _FakeDb(opened))
    sid = f"multi-{uuid.uuid4().hex[:8]}"
    profile = {"name": "Test Student", "program_interest": "B.Tech CSE"}

    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", True)
    await agent_profile_store.save_profile(sid, profile)
    await agent_profile_store.save_profile(sid, profile)
    assert len(opened) == 1

    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", False)
    await agent_profile_store.save_profile(sid, profile)
    assert len(opened) == 2
    agent_profile_store._last_saved.pop(sid, None)


@pytest.mark.asyncio
async def test_one_turn_reads_each_key_once_and_writes_together(several_instances, monkeypatch):
    r = memory._client()
    key = f"sru:profile:multi-{uuid.uuid4().hex[:8]}"
    await r.set(key, '{"name": "Test Student"}')
    commands = []
    real = r.execute_command

    async def counting(*a, **k):
        commands.append(a[0])
        return await real(*a, **k)

    monkeypatch.setattr(r, "execute_command", counting)
    async with memory.turn_reads():
        for _ in range(5):
            assert (await memory._get(key, {}))["name"] == "Test Student"
        await memory._set(key, {"name": "Test Student", "program_interest": "B.Tech CSE"})
        await memory._set(key, {"name": "Test Student", "program_interest": "B.Tech ECE"})
        assert (await memory._get(key, {}))["program_interest"] == "B.Tech ECE"   # the turn sees its own write
        assert commands == ["GET"]                                                # one read, no write yet
        assert "program_interest" not in await real("GET", key)
    stored = await r.get(key)
    assert "B.Tech ECE" in stored                                                 # written when the turn ended
    await r.delete(key)


@pytest.mark.asyncio
async def test_after_the_turn_reads_and_writes_go_straight_to_redis(several_instances):
    r = memory._client()
    key = f"sru:profile:multi-{uuid.uuid4().hex[:8]}"
    async with memory.turn_reads():
        await memory._get(key, {})
    await r.set(key, '{"name": "Changed Elsewhere"}')          # another instance writes after the turn
    assert (await memory._get(key, {}))["name"] == "Changed Elsewhere"
    await memory._set(key, {"name": "Written Now"})
    assert "Written Now" in await r.get(key)
    await r.delete(key)


@pytest.mark.asyncio
async def test_one_process_keeps_its_own_cache_and_no_turn_copy(monkeypatch):
    monkeypatch.setattr(config, "AGENT_LOCAL_CACHE", True)
    async with memory.turn_reads():
        assert memory._turn_cache.get() is None
