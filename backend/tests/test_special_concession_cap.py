"""Tests for special-concession count limits and ₹1,44,000 combined discount cap."""

from app.sru_agent import fee_journey, fees


def test_below_40_allows_up_to_two_concessions_under_cap():
    # 25% on B.Tech CSE (3,00,000) = 75,000; 20,000 + 15,000 = 35,000 -> 1,10,000 <= 1,44,000
    res = fees.calculate_fee(
        "btech_cse",
        percent=90.0,
        concessions=["disability", "sibling"],
    )
    assert res["status"] == "ok"
    assert res["scholarship_percent"] == 25
    assert len(res["concessions_applied"]) == 2
    assert res["concession_first_year"] == "₹35,000"
    assert not any("capped at ₹1,44,000" in f for f in res["flags"])


def test_below_40_enforces_max_two_and_144k_combined_cap():
    # 30% on B.Tech CSE (3,40,000 -> 1,02,000) + orphan (50,000) + sports_international (50,000) + 3rd ignored -> capped at 1,44,000 (concession = 42,000)
    res = fees.calculate_fee(
        "btech_cse",
        percent=95.0,
        concessions=["orphan", "sports_international", "disability"],
    )
    assert res["status"] == "ok"
    assert res["scholarship_percent"] == 30
    assert len(res["concessions_applied"]) == 2
    assert res["concession_first_year"] == "₹42,000"
    assert any("At most 2 special concessions" in f for f in res["flags"])
    assert any("capped at ₹1,44,000" in f for f in res["flags"])


def test_40_percent_allows_only_one_concession_with_no_144k_cap():
    # 40% on B.Tech CSE (3,00,000) = 1,20,000 + orphan (50,000) = 1,70,000 (no 1,44,000 cap); 2nd concession ignored
    res = fees.calculate_fee(
        "btech_cse",
        percent=98.0,
        concessions=["orphan", "disability"],
    )
    assert res["status"] == "ok"
    assert res["scholarship_percent"] == 40
    assert len(res["concessions_applied"]) == 1
    assert res["concession_first_year"] == "₹50,000"
    assert any("only 1 special concession" in f for f in res["flags"])
    assert not any("capped at ₹1,44,000" in f for f in res["flags"])


def test_fee_journey_allows_two_below_40_and_one_at_40():
    by_key = {c["key"]: c for c in fees.load_data()["special_concessions"]}
    c1, c2 = by_key["disability"], by_key["sibling"]

    # Below 40%: keeps both concessions
    st_30 = fee_journey.new_state("btech_cse", "scholarship", scholarship="yes")
    r1 = fee_journey.decide("Apply concession", st_30, {"percent": 95.0}, {"fuzzy_concession": c1})
    r2 = fee_journey.decide("Apply concession", r1["state"], {"percent": 95.0}, {"fuzzy_concession": c2})
    assert len(r2["state"]["concessions"]) == 2

    # At 40%: 2nd replaces 1st (max 1)
    st_40 = fee_journey.new_state("btech_cse", "scholarship", scholarship="yes")
    r3 = fee_journey.decide("Apply concession", st_40, {"percent": 98.0}, {"fuzzy_concession": c1})
    r4 = fee_journey.decide("Apply concession", r3["state"], {"percent": 98.0}, {"fuzzy_concession": c2})
    assert len(r4["state"]["concessions"]) == 1
    assert "only 1 special concession" in r4["text"].lower()


def test_multiselect_concession_card_and_submission():
    # Card metadata reflects <40% (max 2, cap 1,44,000) vs 40% (max 1, no cap)
    card_30 = fee_journey._concession_card("btech_cse", {"percent": 95.0}, {"scholarship": "yes"})
    assert card_30["data"]["max_concessions"] == 2
    assert card_30["data"]["combined_cap"] == 144000

    card_40 = fee_journey._concession_card("btech_cse", {"percent": 98.0}, {"scholarship": "yes"})
    assert card_40["data"]["max_concessions"] == 1
    assert card_40["data"]["combined_cap"] is None

    # Multi-select message applies both concessions below 40%
    st_30 = fee_journey.new_state("btech_cse", "scholarship", scholarship="yes")
    r_multi = fee_journey.decide(
        'Apply the "Sports — International" and "More than 50% Disability" concessions to my fee',
        st_30,
        {"percent": 95.0},
        {},
    )
    assert r_multi is not None
    assert len(r_multi["state"]["concessions"]) == 2

    # Same multi-select message at 40% keeps only 1
    st_40 = fee_journey.new_state("btech_cse", "scholarship", scholarship="yes")
    r_multi_40 = fee_journey.decide(
        'Apply the "Sports — International" and "More than 50% Disability" concessions to my fee',
        st_40,
        {"percent": 98.0},
        {},
    )
    assert r_multi_40 is not None
    assert len(r_multi_40["state"]["concessions"]) == 1
    assert "only 1 special concession" in r_multi_40["text"].lower()


def test_parse_details_ignores_50_percent_inside_disability_concession():
    from app.sru_agent import fee_intake
    parsed = fee_intake.parse_details(
        'Apply the "Sports — International" and "More than 50% Disability" concessions to my fee'
    )
    assert parsed.get("percent") is None
