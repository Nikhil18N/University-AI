"""Regression tests for concurrent and aborted /api/v1/agent/stream turns."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest

from app.sru_agent import memory as agent_memory, router


@pytest.fixture(autouse=True)
def _restore_router_hooks():
    prev_resolver = router._conversation_resolver
    prev_logger = router._on_turn_complete
    yield
    router._conversation_resolver = prev_resolver
    router._on_turn_complete = prev_logger


@pytest.mark.asyncio
async def test_concurrent_agent_stream_requests_are_serialized_in_chronological_order():
    """Two rapid/overlapping sends for one conversation must execute sequentially so timestamps never invert."""
    conv_id = "11111111-1111-1111-1111-111111111111"
    session_id = "multi-send-session-001"
    events_log: list[tuple[str, str]] = []
    saved_turns: list[dict] = []

    async def fake_resolver(sid, cid, msg):
        return conv_id

    async def fake_logger(sid, cid, user_text, answer, tools_used, started_at=None, **_kw):
        saved_turns.append({
            "user": user_text,
            "answer": answer,
            "started_at": started_at,
            "finished_at": datetime.now(timezone.utc),
        })

    router.set_conversation_resolver(fake_resolver)
    router.set_turn_logger(fake_logger)

    turn1_entered = asyncio.Event()

    async def fake_run_agent(message, sid, conversation_id=None, **_kw):
        events_log.append(("start", message))
        if message == "Mess timings":
            turn1_entered.set()
            await asyncio.sleep(0.08)
        yield {"type": "start", "conversation_id": conversation_id}
        yield {"type": "token", "delta": f"Reply to {message}"}
        events_log.append(("end", message))
        yield {
            "type": "done",
            "conversation_id": conversation_id,
            "answer": f"Reply to {message}",
            "tools_used": [],
        }

    async def _consume(msg: str):
        req = router.AgentRequest(session_id=session_id, message=msg, conversation_id=conv_id, source="button")
        resp = await router.agent_stream(req)
        return [chunk async for chunk in resp.body_iterator]

    with (
        patch("app.sru_agent.router.memory.allow_request", return_value=True),
        patch("app.sru_agent.router.run_agent", side_effect=fake_run_agent),
    ):
        t1 = asyncio.create_task(_consume("Mess timings"))
        await turn1_entered.wait()
        t2 = asyncio.create_task(_consume("Hostel fees"))
        await asyncio.gather(t1, t2)
        await agent_memory.flush()

    assert events_log == [
        ("start", "Mess timings"),
        ("end", "Mess timings"),
        ("start", "Hostel fees"),
        ("end", "Hostel fees"),
    ]
    assert len(saved_turns) == 2
    assert saved_turns[0]["user"] == "Mess timings"
    assert saved_turns[1]["user"] == "Hostel fees"
    assert saved_turns[1]["started_at"] >= saved_turns[0]["finished_at"]


@pytest.mark.asyncio
async def test_disconnected_agent_stream_skips_execution_and_never_saves_turn():
    """An aborted SSE stream must neither invoke run_agent if already closed nor queue turn persistence."""
    conv_id = "22222222-2222-2222-2222-222222222222"
    session_id = "multi-send-session-002"
    saved_turns: list[str] = []
    run_calls: list[str] = []

    router.set_conversation_resolver(AsyncMock(return_value=conv_id))

    async def fake_logger(sid, cid, user_text, answer, tools_used, **_kw):
        saved_turns.append(user_text)

    router.set_turn_logger(fake_logger)

    class DisconnectedReq:
        client = None
        headers = {}

        def __init__(self, states: list[bool]):
            self._states = list(states)

        async def is_disconnected(self) -> bool:
            return self._states.pop(0) if len(self._states) > 1 else self._states[0]

    async def fake_run_agent(message, sid, conversation_id=None, **_kw):
        run_calls.append(message)
        yield {"type": "start", "conversation_id": conversation_id}
        yield {"type": "token", "delta": "Answer"}
        yield {"type": "done", "conversation_id": conversation_id, "answer": "Answer", "tools_used": []}

    with (
        patch("app.sru_agent.router.security.ai_turn_refusal", AsyncMock(return_value=None)),
        patch("app.sru_agent.router.run_agent", side_effect=fake_run_agent),
    ):
        # Case A: Client disconnected before execution started.
        req_a = router.AgentRequest(session_id=session_id, message="Hostel life", conversation_id=conv_id)
        resp_a = await router.agent_stream(req_a, request=DisconnectedReq([True]))
        _ = [chunk async for chunk in resp_a.body_iterator]
        assert run_calls == []

        # Case B: Client disconnects mid-stream before "done" is saved/emitted.
        req_b = router.AgentRequest(session_id=session_id, message="Hostel fees", conversation_id=conv_id)
        resp_b = await router.agent_stream(req_b, request=DisconnectedReq([False, False, False, True]))
        _ = [chunk async for chunk in resp_b.body_iterator]
        await agent_memory.flush()
        assert run_calls == ["Hostel fees"]
        assert saved_turns == []
