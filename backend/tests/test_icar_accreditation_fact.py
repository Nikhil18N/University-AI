"""ICAR accreditation (Dec 2026 update): what was accredited, by whom, and for how long.

Sources: Telangana Today, Deccan Chronicle and The Hindu reports of the National Agricultural Education
Accreditation Board (NAEAB) decision. The School of Agriculture and the B.Sc. (Hons.) Agriculture programme are
accredited for five years from 16 March 2026. SR University is the first private university in Telangana and
Andhra Pradesh to get ICAR accreditation at both the school and the programme level. It is an accreditation, not a
ranking, so it must not be described as one (AGENTS.md rule 22).
"""
from datetime import date

from app.sru_agent import fact_service, quick_facts

ICAR = "fact.rankings.icar_accreditation"


def test_icar_fact_names_scope_board_and_validity():
    fact = fact_service.get_fact(ICAR)
    assert fact is not None
    for words in ("School of Agriculture", "B.Sc. (Hons.) Agriculture", "1st private university",
                  "Telangana and Andhra Pradesh", "both the school and the programme level",
                  "National Agricultural Education Accreditation Board (NAEAB)", "five years from 16 March 2026",
                  "not a ranking"):
        assert words in fact.statement, words
    assert "NAEAB" in fact.source
    assert (fact.valid_from, fact.valid_until) == ("2026-03-16", "2031-03-15")
    # no inflated or wrong wording from the earlier record
    for words in ("coveted", "Agricultural Sciences", "Accreditation Order"):
        assert words not in fact.statement + fact.source, words


def test_icar_fact_is_used_until_its_five_years_end():
    fact = fact_service.get_fact(ICAR)
    assert fact_service._is_active(fact, today=date(2026, 12, 12))
    assert fact_service._is_active(fact, today=date(2031, 3, 15))
    assert not fact_service._is_active(fact, today=date(2031, 3, 16))


def test_icar_questions_get_the_icar_fact_first():
    for question in ("Is SRU's agriculture school ICAR accredited?",
                     "How long is the ICAR accreditation valid?",
                     "Who granted SR University's ICAR accreditation?",
                     "Is B.Sc Agriculture at SRU accredited by ICAR?"):
        facts = fact_service.retrieve(question, today=date(2026, 12, 12))
        assert facts and facts[0].fact_id == ICAR, question
        prompt = fact_service.format_facts_for_prompt(facts[:1])
        assert "NAEAB" in prompt and "16 March 2026" in prompt


def test_accreditation_quick_answer_names_both_levels():
    answer = quick_facts.answer("What is SRU's NAAC grade?")
    assert answer is not None
    assert "School of Agriculture and its B.Sc. (Hons.) Agriculture" in answer.text
    assert "both levels" in answer.text
