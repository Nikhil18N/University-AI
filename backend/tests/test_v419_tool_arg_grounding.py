"""v4.19 (P0-2): tool arguments that hold the student's own details must come from the student.

LV06: after "Calculate my scholarship" the model called a tool with 94% marks the student never typed. Fee and
eligibility tools already ignored such a score (v4.17.0), but remember_student_details saved it, and later tools then
trusted the "saved" value. Now nothing the student did not say is saved or used, and the model is told so.
"""
import asyncio
import uuid

from app.sru_agent import memory, tools


def _ctx(message, history=None, profile=None):
    return {"session_id": f"t-{uuid.uuid4().hex[:20]}", "conversation_id": None, "message": message,
            "history": history or [], "profile": profile or {}}


def run(coro):
    return asyncio.run(coro)


def test_invented_marks_are_not_saved_and_the_model_is_told():
    ctx = _ctx("Calculate my scholarship")
    result = run(tools.run_tool("remember_student_details", {"percent": 94, "program_interest": "B.Tech CSE"}, ctx))
    profile = run(memory.get_profile(ctx["session_id"]))
    assert profile.get("percent") in (None, "")
    # Dec 2026: a programme the student never named is not saved either (it was, and later fee steps then spoke of
    # "your B.Tech CSE scholarship" to a student who never chose CSE)
    assert profile.get("program_interest") in (None, "")
    assert result["ignored_values"] == ["percent", "program_interest"] and "NOT given" in result["ignored_note"]
    assert ctx["dropped_args"] == ["remember_student_details.percent", "remember_student_details.program_interest"]


def test_a_programme_the_student_named_is_saved():
    ctx = _ctx("Calculate my scholarship for cse")
    run(tools.run_tool("remember_student_details", {"program_interest": "B.Tech CSE"}, ctx))
    assert run(memory.get_profile(ctx["session_id"]))["program_interest"] == "B.Tech CSE"


def test_marks_the_student_typed_are_saved():
    ctx = _ctx("I got 92% in my intermediate")
    run(tools.run_tool("remember_student_details", {"percent": 92}, ctx))
    assert float(run(memory.get_profile(ctx["session_id"]))["percent"]) == 92
    assert "dropped_args" not in ctx


def test_marks_out_of_1000_count_as_their_percentage():
    ctx = _ctx("I scored 940 out of 1000")
    result = run(tools.run_tool("remember_student_details", {"percent": 94}, ctx))
    assert "ignored_values" not in result
    assert float(run(memory.get_profile(ctx["session_id"]))["percent"]) == 94


def test_marks_from_an_earlier_turn_count():
    ctx = _ctx("what scholarship can I get?", history=[{"role": "user", "text": "I have 88.5 percent"}])
    run(tools.run_tool("remember_student_details", {"percent": 88.5}, ctx))
    assert float(run(memory.get_profile(ctx["session_id"]))["percent"]) == 88.5


def test_invented_name_and_phone_are_not_saved():
    ctx = _ctx("call me back please")
    result = run(tools.run_tool("remember_student_details", {"name": "Rahul Sharma", "phone": "9876543210"}, ctx))
    profile = run(memory.get_profile(ctx["session_id"]))
    assert not profile.get("name") and not profile.get("phone")
    assert set(result["ignored_values"]) == {"name", "phone"}


def test_name_and_phone_the_student_typed_are_saved():
    ctx = _ctx("I'm priya reddy, my number is 98765 43210")
    run(tools.run_tool("remember_student_details", {"name": "Priya Reddy", "phone": "9876543210"}, ctx))
    profile = run(memory.get_profile(ctx["session_id"]))
    assert profile.get("name") == "Priya Reddy" and profile.get("phone") == "9876543210"


def test_fee_tool_ignores_an_assumed_score_and_says_so():
    ctx = _ctx("What is the B.Tech CSE fee?")
    result = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE", "percent": 94}, ctx))
    assert result["ignored_values"] == ["percent"]
    assert ctx["dropped_args"] == ["calculate_fee.percent"]


def test_fee_tool_uses_a_score_the_student_gave():
    ctx = _ctx("I got 94% in inter, what is the B.Tech CSE fee?")
    result = run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE", "percent": 94}, ctx))
    assert "ignored_values" not in result


def test_eligibility_tool_records_a_dropped_score():
    ctx = _ctx("Am I eligible for B.Tech CSE?")
    result = run(tools.run_tool("check_eligibility", {"program": "B.Tech CSE", "percent": 75}, ctx))
    assert result.get("ignored_values") == ["percent"]
    assert ctx["dropped_args"] == ["check_eligibility.percent"]


def test_ignored_values_do_not_leak_between_tool_calls():
    ctx = _ctx("What is the B.Tech CSE fee?")
    run(tools.run_tool("calculate_fee", {"program": "B.Tech CSE", "percent": 94}, ctx))
    second = run(tools.run_tool("get_program_info", {"program": "B.Tech CSE"}, ctx))
    assert "ignored_values" not in second


def test_dropped_args_reach_telemetry():
    from app.sru_agent import observability
    t = observability.PolicyTurnTelemetry(session_id="s", conversation_id=None, message="m", detected_intent="FAQ")
    t.dropped_args = ["calculate_fee.percent"]
    assert observability.build_turn_telemetry_row(t.to_dict()).response_meta["dropped_args"] == ["calculate_fee.percent"]


def test_callback_with_an_invented_number_is_not_saved(monkeypatch):
    saved = []

    async def saver(lead):
        saved.append(lead)
        return {"id": "lead-1"}

    monkeypatch.setattr(tools, "_lead_saver", saver)
    ctx = _ctx("call me back, I'm Kiran Kumar")
    result = run(tools.run_tool("request_counsellor_callback",
                                {"name": "Kiran Kumar", "phone": "9123456789", "consent": True}, ctx))
    assert result["status"] == "invalid" and "Phone" in result["problem"]
    assert ctx["dropped_args"] == ["lead_callback.phone"] and not saved


def test_callback_with_the_typed_name_and_number_is_saved(monkeypatch):
    saved = []

    async def saver(lead):
        saved.append(lead)
        return {"id": "lead-2"}

    monkeypatch.setattr(tools, "_lead_saver", saver)
    ctx = _ctx("yes please call me. Kiran Kumar, 9123456789")
    ctx["lead_confirmed"] = True  # P0-3: the student confirmed this request (see test_v419_action_consent.py)
    result = run(tools.run_tool("request_counsellor_callback",
                                {"name": "Kiran Kumar", "phone": "9123456789", "consent": True}, ctx))
    assert result["status"] == "saved" and saved and saved[0]["phone"] == "9123456789"
