"""Tests for follow-up chip topic matching and Yes/No chip suppression."""

from app.sru_agent import followups


def test_no_hostel_day_scholar_does_not_show_hostel_chips():
    chips = followups.suggest("No hostel, I am a day scholar", tools_used=[], profile={})
    assert not any("hostel" in c.lower() or "mess" in c.lower() or "ac vs non-ac" in c.lower() for c in chips)


def test_switch_to_mtech_or_mca_matches_programs_topic():
    assert followups.topic_of("Switch to M.Tech") == "programs"
    assert followups.topic_of("What about MCA?") == "programs"
    chips = followups.suggest("Switch to M.Tech", tools_used=[], profile={"program_interest": "mtech"})
    assert any("M.Tech" in c for c in chips)


def test_fee_answer_keeps_fee_chips_instead_of_yes_no():
    chips = followups.suggest(
        "What is my BBA fee?",
        tools_used=[{"name": "calculate_fee", "status": "ok"}],
        profile={"program_interest": "bba"},
        answer="The first-year total payable for BBA is ₹1,75,000.\n\nWould you like to calculate your fee with a scholarship?",
    )
    assert chips != ["Yes", "No"]
    assert any("concession" in c.lower() or "hostel" in c.lower() or "apply" in c.lower() for c in chips)
