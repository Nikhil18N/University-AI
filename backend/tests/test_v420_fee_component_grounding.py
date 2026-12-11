"""Dec 2026 (real chat): "Hostel fees" got a B.Tech CSE fee card the student never asked for, next to a hostel
table, and CSE was saved as their programme; another reply gave an AC room price that is not in the fee data.

* A programme the model passes to the fee or eligibility tool is used only when the student chose it.
* Hostel or bus asked on their own: only that charge, from the fee data, with no programme card.
"""
import asyncio
import uuid

from app.sru_agent import fees, memory, quick_facts, tools
from tests.test_v410_fresh_answers_and_fee_plan import _cards, _chat, model  # noqa: F401


def _ctx(message, history=None, profile=None, conv_state=None):
    return {"session_id": f"t-{uuid.uuid4().hex[:20]}", "conversation_id": None, "message": message,
            "history": history or [], "profile": profile or {}, "conv_state": conv_state or {}}


def run(coro):
    return asyncio.run(coro)


def _room_prices():
    return {fees.inr(v) for v in fees.hostel_per_year().values()}


# ------------------------------------------------------------------ the fee tool
def test_hostel_question_with_an_assumed_programme_gives_hostel_charges_only():
    ctx = _ctx("Hostel fees")
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE", "hostel": "ac_4"}, ctx))
    assert res["status"] == "component_only"
    assert set(res["hostel_per_year_with_meals"].values()) == _room_prices()
    assert res["bus_per_year"] == fees.inr(fees.charge_amount("bus"))
    assert "tuition" not in str({k: v for k, v in res.items() if k != "note"}).lower()
    # nothing about CSE was saved for this student
    assert not run(memory.get_profile(ctx["session_id"])).get("program_interest")
    assert ctx["dropped_args"] == ["fee_or_eligibility.program"]


def test_bus_question_with_an_assumed_programme_gives_the_bus_charge_only():
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE", "transport": True}, _ctx("bus fee per year?")))
    assert res["status"] == "component_only" and res["bus_per_year"] == "₹30,000"


def test_programme_the_student_named_is_used():
    ctx = _ctx("hostel fees for cse with AC 4 sharing")
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE", "hostel": "ac_4"}, ctx))
    assert res["status"] == "ok" and res["program_key"] == "btech_cse"
    assert "dropped_args" not in ctx


def test_programme_named_earlier_in_the_chat_is_used():
    ctx = _ctx("and with hostel?", history=[{"role": "user", "text": "what is the fee for ECE"}])
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech ECE", "hostel": "non_ac_4"}, ctx))
    assert res["status"] == "ok" and res["program_key"] == "btech_ece"


def test_programme_this_conversation_is_about_is_used():
    ctx = _ctx("add hostel to my fee", conv_state={"active_program": "btech_ai_robotics", "active_level": "ug"})
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech in AI and Robotics", "hostel": "ac_3"}, ctx))
    assert res["status"] == "ok" and res["program_key"] == "btech_ai_robotics"


def test_assumed_programme_falls_back_to_the_chosen_one():
    """The model passed another programme; the one the student is discussing is used instead."""
    ctx = _ctx("what will my fee be", conv_state={"active_program": "bba", "active_level": "ug"})
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE"}, ctx))
    assert res["status"] == "ok" and res["program_key"] == "bba"


def test_fee_question_with_no_programme_chosen_asks_which_one():
    res = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE"}, _ctx("what are the btech fees")))
    assert res["status"] in ("unknown_program", "ask_program") or res.get("known_programs")
    assert res.get("program_key") != "btech_cse"


def test_eligibility_ignores_an_assumed_programme():
    ctx = _ctx("am I eligible? I got 70%")
    res = run(tools.run_tool("check_eligibility", {"program": "B.Tech CSE", "percent": 70}, ctx))
    assert res.get("program") != "B.Tech CSE (AIML, Data Science, Cyber Security, Robotics and Automation, Quantum AI)"
    assert not run(memory.get_profile(ctx["session_id"])).get("program_interest")


# ------------------------------------------------------------------ "Hostel fees" in the chat
def test_hostel_fees_answer_comes_from_the_fee_data():
    qa = quick_facts.answer("Hostel fees", {}, {})
    lo, hi = min(fees.hostel_per_year().values()), max(fees.hostel_per_year().values())
    assert fees.inr(lo) in qa.text and fees.inr(hi) in qa.text
    assert "₹1,30,000" not in qa.text
    assert [c["type"] for c in qa.cards] == ["fee_breakdown"]
    assert qa.chips[0] == "Calculate my fee"


def test_hostel_fees_offers_to_add_it_to_the_programme_being_discussed():
    qa = quick_facts.answer("what is the hostel fee?", {}, {"active_program": "btech_cse"})
    assert qa.chips[0] == "Add hostel to my B.Tech CSE fee"


def test_other_hostel_questions_are_not_taken_by_the_fee_answer():
    for msg in ("add hostel to my fee", "hostel fees for cse", "hostel life", "is hostel compulsory"):
        qa = quick_facts.answer(msg, {}, {})
        assert not qa or not qa.cards or qa.cards[0].get("type") != "fee_breakdown", msg


async def test_hostel_fees_in_a_chat_shows_one_hostel_card_and_no_programme_card(model):
    out = await _chat(["Hostel fees"])
    done = out[-1]
    assert not _cards(done, "calculate_fee")
    assert len(_cards(done, "fee_breakdown")) == 1
    assert "B.Tech CSE" not in done["answer"]
