"""One small card per reply (11 Dec 2026 chat export, docs/88).

A reply showed a stack of cards (a topic card, two videos, a generic card). Each reply now keeps the first
information or media card, the first form and the status cards of what this turn did.
"""
from __future__ import annotations

from app.sru_agent import card_budget, response_builder


def _c(kind: str) -> dict:
    return {"type": kind, "data": {}}


def _types(cards) -> list[str]:
    return [c["type"] for c in cards]


def test_only_the_first_information_card_is_kept():
    assert _types(card_budget.trim([_c("calculate_fee"), _c("fee_breakdown"), _c("placement_highlights")])) == [
        "calculate_fee"]


def test_topic_videos_do_not_stack_under_a_topic_card():
    assert _types(card_budget.trim([_c("hostel_facilities"), _c("video_recommendations")])) == ["hostel_facilities"]
    assert _types(card_budget.trim([_c("campus_tour"), _c("placement_highlights"), _c("video_recommendations")])) == [
        "campus_tour"]


def test_videos_the_student_asked_for_come_first_and_stay():
    assert _types(card_budget.trim([_c("get_university_videos"), _c("hostel_facilities")])) == [
        "get_university_videos"]
    assert _types(card_budget.trim([_c("video_recommendations")])) == ["video_recommendations"]


def test_one_form_with_the_answer_card():
    cards = [_c("calculate_fee"), _c("counsellor_marks_input"), _c("counsellor_board_selection")]
    assert _types(card_budget.trim(cards)) == ["calculate_fee", "counsellor_marks_input"]
    assert _types(card_budget.trim([_c("contact_details_form"), _c("programme_catalogue")])) == [
        "contact_details_form"]


def test_status_cards_of_this_turn_are_always_kept():
    cards = [_c("agent_plan"), _c("fee_summary"), _c("request_counsellor_callback"), _c("get_contact_and_apply_links")]
    assert _types(card_budget.trim(cards)) == ["agent_plan", "fee_summary", "request_counsellor_callback"]


def test_a_reply_with_its_own_table_gets_no_second_table():
    answer = "| Room | Fee |\n|---|---:|\n| 4-sharing, Non-AC | ₹1,15,000 |"
    assert _types(card_budget.trim([_c("fee_breakdown"), _c("hostel_facilities")], answer)) == ["hostel_facilities"]
    assert _types(card_budget.trim([_c("comparison")], answer)) == []
    assert _types(card_budget.trim([_c("calculate_fee")], answer)) == ["calculate_fee"]   # the student's own fee card
    assert _types(card_budget.trim([_c("fee_breakdown")], "Hostel rooms start at ₹1,15,000.")) == ["fee_breakdown"]


def test_no_cards_and_odd_entries():
    assert card_budget.trim([]) == [] and card_budget.trim(None) == []
    assert _types(card_budget.trim([_c("find_faculty"), "not a card", _c("comparison")])) == ["find_faculty"]


def test_every_reply_goes_through_the_budget():
    done = response_builder._done("c1", "Hostel rooms start at ₹1,15,000 a year.",
                                  cards=[_c("hostel_facilities"), _c("video_recommendations"), _c("campus_tour")])
    assert _types(done["cards"]) == ["hostel_facilities"]
