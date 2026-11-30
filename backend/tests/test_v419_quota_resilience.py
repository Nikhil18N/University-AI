"""v4.19 (P0-6): rate limits and slow turns end in the helpful busy reply, and retries are spread out."""
import asyncio
import time

import pytest

from app.sru_agent import agent, config, llm_loop


def test_an_exhausted_time_budget_is_reported_as_busy():
    for budget, unavailable in ((llm_loop._remaining_budget, llm_loop.ModelUnavailable),
                                (agent._remaining_budget, agent.ModelUnavailable)):
        link = {"deadline": time.monotonic() - 1}
        with pytest.raises(unavailable):
            budget(link)
        assert link["error_kind"] == "busy"


def test_a_rate_limit_already_classified_keeps_its_kind():
    link = {"deadline": time.monotonic() - 1, "error_kind": "rate"}
    with pytest.raises(llm_loop.ModelUnavailable):
        llm_loop._remaining_budget(link)
    assert link["error_kind"] == "rate"


def test_retry_waits_are_jittered_within_25_percent(monkeypatch):
    class Busy(Exception):
        code = 503

    waits = set()
    for _ in range(40):
        link = {"model_idx": 0, "models": ["only-model"], "fixed": True, "thinking": False}
        wait = asyncio.run(llm_loop._handle_call_error(Busy("503 unavailable"), link, 0, "only-model"))
        base = config.AGENT_RETRY_DELAYS[0]
        assert 0.75 * base - 1e-9 <= wait <= 1.25 * base + 1e-9
        waits.add(round(wait, 4))
    assert len(waits) > 1          # not the same instant for every student


def test_busy_turns_are_counted_in_telemetry():
    link = {"deadline": time.monotonic() - 1}
    with pytest.raises(llm_loop.ModelUnavailable):
        llm_loop._remaining_budget(link)
    assert "timeout" in link["errors"]
