"""v4.19 (P0-3): a callback or campus-visit request is sent only after the student confirms it.

LV07: a campus-visit request was sent although the student never confirmed it. The model's consent=true is no
longer enough: the student must say yes to the confirmation question (or tap the confirm button).
"""
import asyncio
import uuid

import pytest

from app.sru_agent import memory, tools


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def saved(monkeypatch):
    leads = []

    async def saver(lead):
        leads.append(lead)
        return {"id": f"lead-{len(leads)}"}

    monkeypatch.setattr(tools, "_lead_saver", saver)
    return leads


def _ctx(message, history=None, conv_state=None, source="typed", profile=None):
    return {"session_id": f"c-{uuid.uuid4().hex[:20]}", "conversation_id": None, "message": message,
            "history": history or [], "conv_state": conv_state or {}, "source": source, "profile": profile or {}}


ARGS = {"name": "Kiran Kumar", "phone": "9123456789", "consent": True}
TYPED = "Kiran Kumar 9123456789, please call me"


def test_model_consent_alone_does_not_send(saved):
    ctx = _ctx(TYPED)
    result = run(tools.run_tool("request_counsellor_callback", ARGS, ctx))
    assert result["status"] == "needs_confirmation" and result["phone_last4"] == "6789"
    assert "Do NOT say it was sent" in result["ask_student"]
    assert not saved
    state = run(memory.get_conversation_state(ctx["session_id"], None))
    assert state["confirm_lead"]["type"] == "callback" and state["pending_action"] == "callback"


def test_yes_in_the_next_turn_sends_exactly_that_request(saved):
    first = _ctx(TYPED)
    run(tools.run_tool("request_counsellor_callback", ARGS, first))
    state = run(memory.get_conversation_state(first["session_id"], None))
    history = [{"role": "user", "text": TYPED}, {"role": "model", "text": "Shall I send it?"}]
    second = {**_ctx("yes", history=history, conv_state=state), "session_id": first["session_id"]}
    result = run(tools.run_tool("request_counsellor_callback", ARGS, second))
    assert result["status"] == "saved" and len(saved) == 1
    assert run(memory.get_conversation_state(first["session_id"], None)).get("confirm_lead") is None


def test_yes_for_another_number_does_not_send(saved):
    first = _ctx(TYPED)
    run(tools.run_tool("request_counsellor_callback", ARGS, first))
    state = run(memory.get_conversation_state(first["session_id"], None))
    history = [{"role": "user", "text": TYPED + " or 9000000001"}, {"role": "model", "text": "Shall I send it?"}]
    second = {**_ctx("yes", history=history, conv_state=state), "session_id": first["session_id"]}
    result = run(tools.run_tool("request_counsellor_callback", {**ARGS, "phone": "9000000001"}, second))
    assert result["status"] == "needs_confirmation" and not saved


def test_a_stale_yes_does_not_send(saved):
    first = _ctx(TYPED)
    run(tools.run_tool("request_counsellor_callback", ARGS, first))
    state = run(memory.get_conversation_state(first["session_id"], None))
    history = [{"role": "user", "text": TYPED}] + [{"role": "model", "text": "..."}] * 5
    later = {**_ctx("yes", history=history, conv_state=state), "session_id": first["session_id"]}
    assert run(tools.run_tool("request_counsellor_callback", ARGS, later))["status"] == "needs_confirmation"
    assert not saved


def test_a_campus_visit_needs_confirmation_too(saved):
    ctx = _ctx("Book a campus visit for me. Kiran Kumar 9123456789")
    result = run(tools.run_tool("request_campus_visit_callback", ARGS, ctx))
    assert result["status"] == "needs_confirmation" and not saved


def test_an_action_button_alone_does_not_send(saved):
    """Tapping "Talk to a counsellor" / "Book a visit" starts a request; it is not the confirmation."""
    ctx = _ctx("Talk to a counsellor", source="button", history=[{"role": "user", "text": TYPED}])
    assert run(tools.run_tool("request_counsellor_callback", ARGS, ctx))["status"] == "needs_confirmation"
    assert not saved


def test_tapping_yes_send_it_after_the_question_sends(saved):
    first = _ctx(TYPED)
    run(tools.run_tool("request_counsellor_callback", ARGS, first))
    state = run(memory.get_conversation_state(first["session_id"], None))
    history = [{"role": "user", "text": TYPED}, {"role": "model", "text": "Shall I send it?"}]
    tap = {**_ctx("Yes, send it", source="button", history=history, conv_state=state), "session_id": first["session_id"]}
    assert run(tools.run_tool("request_counsellor_callback", ARGS, tap))["status"] == "saved" and len(saved) == 1


def test_preferred_time_survives_the_confirmation(saved):
    first = _ctx(TYPED + " tomorrow evening")
    run(tools.run_tool("request_counsellor_callback", {**ARGS, "preferred_time": "tomorrow evening"}, first))
    state = run(memory.get_conversation_state(first["session_id"], None))
    history = [{"role": "user", "text": TYPED}, {"role": "model", "text": "Shall I send it?"}]
    yes = {**_ctx("yes", history=history, conv_state=state), "session_id": first["session_id"]}
    run(tools.run_tool("request_counsellor_callback", ARGS, yes))
    assert saved and saved[0]["metadata"]["preferred_time"] == "tomorrow evening"


def test_confirm_words_in_indian_languages():
    for word in ("yes", "Yes, send it", "ok", "haan", "avunu", "sare", "confirm"):
        assert tools._CONFIRM_YES.match(word), word
    for word in ("no", "not now", "what is the fee?", "maybe later"):
        assert not tools._CONFIRM_YES.match(word), word
