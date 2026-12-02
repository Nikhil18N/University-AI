"""Regression tests for course comparisons (not fees-only) and profile-aware quick_facts."""
from app.sru_agent import fees, quick_facts, tools


def test_compare_programs_includes_eligibility_duration_and_holistic_instruction():
    res = fees.compare_programs("btech_cse", "btech_ece")
    assert res["status"] == "ok"
    assert len(res["comparison"]) == 2
    for row in res["comparison"]:
        assert row["level"] in ("ug", "pg")
        assert row["duration_years"] == 4
        assert row["minimum_percent"] is not None
        assert row["eligibility"]
        assert row["tuition_first_year"]
    assert "fees only" not in res["instruction"].lower()
    assert "curriculum" in res["instruction"].lower()


def test_compare_programs_tool_selection_includes_search_and_info():
    selected = tools.select_tools_for_message("CSE vs Civil", {}, {})
    assert "compare_programs" in selected
    assert "get_program_info" in selected
    assert "search_university_info" in selected


def test_quick_facts_per_semester_and_course_total_respect_profile_program():
    prof = {"program_interest": "mba"}
    sem = quick_facts.answer("What is the per semester fee?", prof)
    assert sem is not None
    assert "MBA" in sem.text
    assert "B.Tech CSE" not in sem.text

    tot = quick_facts.answer("What is the total fee for 2 years?", prof)
    assert tot is not None
    assert "MBA" in tot.text
    assert "B.Tech CSE" not in tot.text
