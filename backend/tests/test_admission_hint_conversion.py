"""Tests for consultative 1% admission hint conversion and strict domain/level relevance."""
from __future__ import annotations

import pytest

from app.sru_agent import agent, followups, quick_facts, response_builder, tools
from app.sru_agent.prompt import PROMPT_VERSION, build_static_prefix, build_system_prompt


def test_prompt_enforces_relevant_admission_conversion_and_keeps_scope():
    static = build_static_prefix()
    assert PROMPT_VERSION == "2026-12-02.1"
    assert "CONSULTATIVE ADMISSION CONVERSION (RELEVANT ONLY, GEMINI STYLE)" in static
    assert "NEVER ASSUME OR DUMP UNRELATED COURSES" in static
    assert "suggest B.Tech, MBA, BBA, B.Sc Agriculture" not in static
    # SCOPE contract remains intact and positioned before TOOLS FIRST
    scope = static[static.index("SCOPE:"):static.index("ANTI-REPETITION")]
    assert static.index("SCOPE:") < static.index("TOOLS FIRST")
    assert "Never teach subject or exam topics, even for SRU exams or as follow-ups" in scope
    assert "SRU's own rules are fine" in scope


def test_admission_hint_note_maps_subtle_hints_strictly_without_irrelevant_courses():
    bio = response_builder._reply_brief("I like biology and healthcare careers", None)
    assert bio and "B.Tech Biotechnology" in bio and "B.Sc Agriculture" in bio
    assert "never use" not in bio.lower() and "do not mention unrelated cse/mba" in bio.lower()

    pg_bio = response_builder._reply_brief(
        "What options exist if I like biology?",
        None,
        conv_state={"active_level": "pg"},
    )
    assert pg_bio and "M.Sc" in pg_bio and "MBA in Agri Business" in pg_bio
    assert "never suggest UG programmes" in pg_bio

    design = response_builder._reply_brief("I love sketching and UI/UX design", None)
    assert design and "B.Des (Design)" in design

    concession = response_builder._reply_brief("I am from Pune and fees look costly for my budget", None)
    assert concession and "get_special_concessions" in concession

    low_marks = response_builder._reply_brief("My maths is weak and I got low marks, any chance?", None)
    assert low_marks and "without promising a seat" in low_marks

    exact_course = response_builder._reply_brief("Tell me about B.Tech CSE curriculum", None)
    assert exact_course is None


def test_tool_selection_picks_concessions_and_domain_tools_for_weak_hints():
    for msg in (
        "I am from Pune and fees look a bit high",
        "My father is in the army",
        "I am a national sports player looking for courses",
    ):
        picked = tools.select_tools_for_message(msg, {}, {})
        assert "get_special_concessions" in picked, (msg, picked)
        assert len(picked) <= 4

    for msg in (
        "I enjoy biology and want to explore options",
        "Confused after inter, interested in design",
    ):
        picked = tools.select_tools_for_message(msg, {}, {})
        assert "list_programs" in picked, (msg, picked)
        assert "start_guided_check" in picked, (msg, picked)
        assert len(picked) <= 4


def test_not_offered_pivots_only_to_relevant_alternatives():
    med = quick_facts.answer("Do you offer MBBS or medicine?")
    assert med and "isn't among the programmes" in med.text
    assert "B.Tech Biotechnology with AI" in med.text
    assert "B.Sc Agriculture" in med.text
    assert "Mechanical" not in med.text and "BBA" not in med.text

    arch = quick_facts.answer("Do you have Architecture?")
    assert arch and "isn't among the programmes" in arch.text
    assert "B.Des" in arch.text and "Civil" in arch.text
    assert "B.Sc Agriculture" not in arch.text and "MBA" not in arch.text


def test_scholarship_for_score_does_not_push_unrequested_btech_cse():
    res = quick_facts.answer("I got 95% in cbse, what scholarship do I get?")
    assert res and "merit scholarship" in res.text
    assert "B.Tech CSE" not in res.text


def test_followup_and_small_talk_chips_stay_strictly_relevant_to_hint_or_level():
    bio_chips = followups.suggest("I like biology and biotech ideas", tools_used=[], profile={})
    assert any("Biotechnology" in c or "BiPC" in c or "Agriculture" in c for c in bio_chips)
    assert not any("B.Tech CSE" in c or "MBA" in c for c in bio_chips)

    design_chips = followups.suggest("Interested in design and creative fields", tools_used=[], profile={})
    assert any("B.Des" in c for c in design_chips)
    assert not any("B.Tech CSE" in c for c in design_chips)

    budget_chips = followups.suggest("It feels too expensive for our budget", tools_used=[], profile={})
    assert any("concession" in c.lower() for c in budget_chips)
    assert any("counsellor" in c.lower() for c in budget_chips)

    parent_chips = followups.suggest("My parents are worried about campus safety", tools_used=[], profile={})
    assert any("curfew" in c.lower() or "security" in c.lower() for c in parent_chips)
    assert any("counsellor" in c.lower() for c in parent_chips)
    assert not any("B.Tech CSE" in c for c in parent_chips)

    pg_st_chips = agent._small_talk_chips({}, {"active_level": "pg"})
    assert any("MBA" in c or "M.Tech" in c or "PG" in c for c in pg_st_chips)
    assert not any("B.Tech CSE" in c for c in pg_st_chips)

    fresh_st_chips = agent._small_talk_chips({}, {})
    assert not any("B.Tech CSE" in c for c in fresh_st_chips)


def test_model_prompt_receives_pg_hint_without_ug_bleed():
    brief = response_builder._reply_brief(
        "My father works in defence and I want management options",
        None,
        conv_state={"active_level": "pg"},
    )
    prompt = build_system_prompt(profile={}, reply_brief=brief)
    assert "ADMISSION HINT DETECTED" in prompt
    assert "MBA" in prompt and "get_special_concessions" in prompt
