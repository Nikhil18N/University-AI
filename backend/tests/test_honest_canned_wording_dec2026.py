"""Canned SRU overviews follow AGENTS.md rule 22 (docs/79): verified facts in their own wording, no unsourced
"premier", "elite", "dream career" or "marquee", and NBA Tier-I named as a programme accreditation."""
import re

from app.sru_agent import agent, policy_engine

INFLATED = re.compile(r"\b(premier|elite|marquee|dream career|top-ranked|top-tier|powerhouse|exceptional|prestigious)\b",
                      re.IGNORECASE)


def test_about_and_why_sru_texts_have_no_inflated_words():
    for text in (agent._ABOUT_SRU_TEXT, agent._WHY_CHOOSE_SRU_TEXT):
        assert not INFLATED.search(text), INFLATED.search(text).group(0)
        assert "Tier-1 NBA" not in text and "NBA Tier-I" in text
        assert "₹51 LPA" in text  # the verified figures stay


def test_offline_why_sru_answer_has_no_inflated_words():
    import inspect
    source = inspect.getsource(policy_engine)
    start = source.index('if policy.intent_id == "WHY_CHOOSE_SRU":')
    block = source[start:start + 2500]
    assert not INFLATED.search(block.split("\n", 2)[2]), INFLATED.search(block.split("\n", 2)[2]).group(0)
