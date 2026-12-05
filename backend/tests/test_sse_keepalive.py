"""SSE keep-alive on /api/v1/agent/stream (Dec 2026).

A widget answer stopped after its first bullet and showed a blinking cursor for good: the connection stayed open but
nothing more arrived, and the widget had no way to tell a slow turn from a dead one. The stream now sends an SSE
comment (": keep-alive") while a turn is still working, and the widget gives up on a stream that sends nothing at all.
"""
from __future__ import annotations

import asyncio
import json
from unittest.mock import patch

import pytest

from app.sru_agent import config, router


async def _collect(gen):
    return [chunk async for chunk in gen]


async def _chunks(*steps):
    """Yield strings; a float in ``steps`` is a pause of that many seconds."""
    for step in steps:
        if isinstance(step, float):
            await asyncio.sleep(step)
        else:
            yield step


@pytest.mark.asyncio
async def test_a_slow_gap_sends_keepalive_comments_between_chunks():
    out = await _collect(router._with_keepalive(_chunks("a", 0.35, "b"), 0.1))
    assert out[0] == "a" and out[-1] == "b"
    middle = out[1:-1]
    assert middle and set(middle) == {router.SSE_KEEPALIVE}
    assert router.SSE_KEEPALIVE.startswith(":") and router.SSE_KEEPALIVE.endswith("\n\n")


@pytest.mark.asyncio
async def test_a_fast_stream_gets_no_keepalive():
    assert await _collect(router._with_keepalive(_chunks("a", "b", "c"), 0.5)) == ["a", "b", "c"]


@pytest.mark.asyncio
@pytest.mark.parametrize("interval", [0, -1])
async def test_keepalive_can_be_turned_off(interval):
    assert await _collect(router._with_keepalive(_chunks("a", 0.15, "b"), interval)) == ["a", "b"]


@pytest.mark.asyncio
async def test_an_error_in_the_stream_still_reaches_the_response():
    async def failing():
        yield "a"
        raise ValueError("boom")

    seen = []
    with pytest.raises(ValueError, match="boom"):
        async for chunk in router._with_keepalive(failing(), 0.1):
            seen.append(chunk)
    assert seen == ["a"]


@pytest.mark.asyncio
async def test_a_turn_cancelled_from_inside_ends_the_response_instead_of_keeping_it_alive_forever():
    """A CancelledError raised inside the turn (an awaited task that was cancelled) must end the stream; otherwise
    the keep-alive would hide a dead turn from the widget's stall limit."""
    async def cancelled_inside():
        yield "a"
        await asyncio.sleep(0.05)
        raise asyncio.CancelledError()

    out = await asyncio.wait_for(_collect(router._with_keepalive(cancelled_inside(), 0.02)), timeout=2)
    assert out[0] == "a" and set(out[1:]) <= {router.SSE_KEEPALIVE}


@pytest.mark.asyncio
async def test_closing_the_response_early_cancels_the_turn():
    state = {"cleaned_up": False}

    async def slow():
        try:
            yield "a"
            await asyncio.sleep(30)
            yield "never"
        finally:
            state["cleaned_up"] = True

    gen = router._with_keepalive(slow(), 0.05)
    assert await gen.__anext__() == "a"
    await gen.aclose()
    assert state["cleaned_up"] is True


@pytest.mark.asyncio
async def test_agent_stream_sends_keepalive_during_a_slow_turn_and_the_events_still_parse(monkeypatch):
    """The endpoint itself: a turn that is quiet for a while (a slow model round) keeps the connection alive, and a
    client that reads only ``data:`` lines (the widget) still gets start, token and done."""
    monkeypatch.setattr(config, "AGENT_SSE_KEEPALIVE_SECONDS", 0.1)
    prev_resolver, prev_logger = router._conversation_resolver, router._on_turn_complete
    router._conversation_resolver = None
    router._on_turn_complete = None

    async def slow_run_agent(message, sid, conversation_id=None, **_kw):
        yield {"type": "start", "conversation_id": conversation_id}
        await asyncio.sleep(0.35)
        yield {"type": "token", "delta": "Campus facilities: "}
        yield {"type": "done", "conversation_id": conversation_id, "answer": "Campus facilities: ...", "tools_used": []}

    try:
        with (
            patch("app.sru_agent.router.memory.allow_request", return_value=True),
            patch("app.sru_agent.router.run_agent", side_effect=slow_run_agent),
        ):
            req = router.AgentRequest(session_id="keepalive-session-0001", message="Tell me about the campus",
                                      source="typed")
            resp = await router.agent_stream(req)
            chunks = await _collect(resp.body_iterator)
    finally:
        router._conversation_resolver, router._on_turn_complete = prev_resolver, prev_logger

    assert router.SSE_KEEPALIVE in chunks
    events = [json.loads(line[6:]) for chunk in chunks for line in str(chunk).splitlines() if line.startswith("data: ")]
    assert [e["type"] for e in events] == ["start", "token", "done"]
    assert chunks.index(router.SSE_KEEPALIVE) > 0   # never before the turn's first event in this case
