"""Fixes from the 1 Dec 2026 audit of the v4.19.x work (code review of PRs #62, #67, #68, #69, #70)."""
from __future__ import annotations

import asyncio
import uuid

import pytest

from app.sru_agent import agent, fee_journey, fees, library, memory, router, tools


# 1. "applying for B.Tech" is not a degree mark
@pytest.mark.parametrize("message,degree", [
    ("I got 90% in 12th, applying for B.Tech CSE", False),
    ("I have 85% and want admission in BBA", False),
    ("85% for MBA", False),
    ("I scored 78% in my degree", True),
    ("my B.Tech percentage is 72", True),
    ("graduation marks 65%", True),
    ("I got 80% in degree", True),
    ("78% in my degree but 90% in inter", False),   # 12th mentioned: the mark is ambiguous, never a degree mark
])
def test_only_the_students_own_degree_counts_as_a_degree_mark(message, degree):
    assert agent.names_own_degree_mark(message) is degree


# 2. "None of these" clears every earlier concession pick
def test_none_of_these_clears_the_concessions_list():
    a, b = fees.load_data()["special_concessions"][:2]
    st = {"active": True, "program": "btech_cse", "awaiting": "concession", "scholarship": "yes",
          "concession": dict(b), "concessions": [dict(a), dict(b)]}
    out = fee_journey.decide("None of these apply", st, {"percent": 90.0, "board": "state_board"}, {"seed": "s"})
    assert out is not None
    new_state = out.get("state") or {}
    assert not fee_journey._selected_concessions(new_state)


# 7. the cap wording only mentions a merit scholarship the student has
def test_cap_wording_does_not_claim_a_40_percent_scholarship():
    src = open(fee_journey.__file__, encoding="utf-8").read()
    assert "With 40% merit scholarship, only" not in src
    assert "At most {max_allowed} special concessions apply" in src


# 8. no contradictory "whether they can be combined" flag
def test_fee_result_has_no_contradictory_combination_flag():
    concs = fees.load_data()["special_concessions"][:2]
    res = fees.calculate_fee("btech_cse", percent=60, board="state_board", concessions=concs)
    flags = " ".join(res.get("flags") or [])
    assert "whether they can be combined" not in flags
    assert "verifies its proof" in flags


# 6. an eligibility check never deletes a finished fee evaluation for another programme
def test_eligibility_check_keeps_a_finished_evaluation():
    sid, conv = f"aud-{uuid.uuid4().hex[:8]}", f"conv-aud-{uuid.uuid4().hex[:8]}"

    async def run():
        await memory.update_profile(sid, program_interest="btech_cse", percent=88.0, board="state_board")
        await memory.update_conversation_state(sid, conv, active_program="btech_cse",
                                               fee_eval={"program": "btech_cse", "final_shown": True},
                                               last_fee_args={"program": "btech_cse", "percent": 88.0})
        st = await memory.get_conversation_state(sid, conv)
        prof = await memory.get_profile(sid)
        ctx = {"session_id": sid, "conversation_id": conv, "profile": prof, "conv_state": st}
        await tools.run_tool("check_eligibility", {"program": "bba"}, ctx)
        return await memory.get_conversation_state(sid, conv), await memory.get_profile(sid)

    st, prof = asyncio.run(run())
    assert (st.get("fee_eval") or {}).get("program") == "btech_cse"
    assert st.get("last_fee_args") and st.get("active_program") == "btech_cse"
    assert prof.get("program_interest") == "btech_cse"


# 9. narrow library questions keep their own answer; a failed read is retried
@pytest.mark.parametrize("message", ["Is the library open on Sunday?", "is library open today", "library open now?"])
def test_hours_questions_get_no_showcase(message):
    assert not library.is_overview(message)


def test_a_failed_profile_read_is_not_remembered(monkeypatch):
    library.facts.cache_clear()
    monkeypatch.setattr(library, "_text", lambda: "")
    assert library.facts() is None
    monkeypatch.undo()
    assert library.facts() is not None


# 10. a lock with a waiting turn is never dropped
def test_conversation_lock_keeps_waiters_serialised():
    async def run():
        order = []

        async def turn(name, hold):
            async with router._conv_lock("conv-x"):
                order.append(f"{name}+")
                await asyncio.sleep(hold)
                order.append(f"{name}-")

        router._conv_locks.update({f"filler-{i}": asyncio.Lock() for i in range(5001)})
        try:
            await asyncio.gather(turn("A", 0.02), turn("B", 0.01), turn("C", 0))
        finally:
            for k in [k for k in router._conv_locks if k.startswith("filler-")]:
                router._conv_locks.pop(k, None)
        return order

    order = asyncio.run(run())
    # never two turns inside at once: every "+" is followed by its own "-"
    assert all(order[i][0] == order[i + 1][0] for i in range(0, len(order), 2)), order
    assert "conv-x" not in router._conv_lock_users
