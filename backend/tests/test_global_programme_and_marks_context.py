"""Regression tests for global programme-switching, PG marks reuse, and eligibility context."""

from app.sru_agent import dialogue, fee_intake, fee_journey


def test_pg_fee_intake_reuses_existing_percent_when_switching_pg_program():
    """Once PG marks (78%) are in profile, switching M.Tech -> MCA should calculate without re-asking."""
    profile = {"program_interest": "mca", "percent": 78.0}
    step = fee_intake.decide(
        "Calculate my scholarship. Fee and scholarship for my marks",
        profile,
        {"counsellor_mode": True, "program": "mca"},
    )
    assert step is not None
    assert step["action"] == "calculate"
    assert step["args"]["program"] == "mca"
    assert step["args"]["percent"] == 78.0


def test_eligibility_followup_inherits_active_program_interest():
    """One-word 'Eligibility' after discussing M.Tech should check M.Tech directly, not re-ask programme."""
    res = dialogue.decide(
        "Eligibility",
        {},
        {"program_interest": "mtech", "percent": 78.0},
    )
    assert res is not None
    assert "Which programme are you interested in?" not in res["text"]
    assert "M.Tech" in res["text"]


def test_fee_journey_after_scholarship_respects_switched_program():
    """Switching active programme in fee_evaluation state must not emit the old programme's slab text."""
    old_state = fee_journey.new_state("mtech", "final_request", scholarship="yes")
    old_state["final_shown"] = True
    switched = {**old_state, "program": "mca", "program_label": None, "final_shown": False, "blocked": None}

    res = fee_journey.after_scholarship(
        switched,
        {"percent": 78.0, "program_interest": "mca"},
        "**78%** puts you in the **20% scholarship** slab for MCA.",
        eligible=True,
        seed="test-mca",
    )
    assert res["state"]["program"] == "mca"
    assert "M.Tech" not in res["text"]


def test_pg_and_ug_program_keys_cover_all_courses():
    """Verify PG vs UG level detection works uniformly across all courses in fee_policy."""
    from app.sru_agent import fees
    data = fees.load_data()["programs"]
    assert data["btech_cse"].get("level", "ug") == "ug"
    assert data["bba"].get("level", "ug") == "ug"
    assert data["mtech"].get("level", "ug") == "pg"
    assert data["mca"].get("level", "ug") == "pg"
    assert data["mba"].get("level", "ug") == "pg"
