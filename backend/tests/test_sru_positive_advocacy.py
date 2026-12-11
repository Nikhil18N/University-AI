"""Rankings, comparisons and criticism: honest, balanced answers (docs/79; replaced "positive advocacy" in Dec 2026)."""

from pathlib import Path
from app.services.guardrail_service import normalize_positive_brand_advocacy
from app.sru_agent.prompt import build_system_prompt, PROMPT_VERSION
from app.sru_agent import knowledge


def test_guardrail_keeps_honest_ranking_openings():
    """Dec 2026 (docs/79): an honest "not #1" answer is no longer rewritten into an unverified superlative."""
    raw = (
        "SR University is not ranked number one in India overall, but it holds strong positions across "
        "national and global frameworks.\n\n"
        "THE World University Rankings 2027: Placed 7th in India among private universities and 6th in India in Research Quality."
    )
    assert normalize_positive_brand_advocacy(raw) == raw
    no_raw = "No, SR University is not ranked number one in India. However, it is ranked 91st in NIRF Engineering."
    assert normalize_positive_brand_advocacy(no_raw) == no_raw
    fee_raw = "Yes, SR University's fees are higher than some local colleges. Scholarships of 10%–40% can lower them."
    out = normalize_positive_brand_advocacy(fee_raw)
    assert out == fee_raw and "premier" not in out and "Tier-1 accreditations" not in out


def test_guardrail_preserves_standard_text():
    standard = "SR University is ranked 91st in India for Engineering by NIRF 2025."
    assert normalize_positive_brand_advocacy(standard) == standard


def test_system_prompt_has_honest_balanced_rule_not_defender_rule():
    prompt = build_system_prompt()
    assert "HONEST, BALANCED ANSWERS" in prompt
    assert "DEFENDER OF SR UNIVERSITY" not in prompt and "champion SRU" not in prompt
    assert "never \"audited\"" in prompt and "not a university tier" in prompt
    assert "I am SRU Buddy, SR University's AI assistant, designed to help you with university-related information and services." in prompt
    assert PROMPT_VERSION >= "2026-12-11.1"


def test_agents_md_rule_22_is_honest_answers():
    agents_file = Path(__file__).resolve().parents[2] / "AGENTS.md"
    content = agents_file.read_text(encoding="utf-8")
    assert "22. Honest, Balanced Answers & Professional Conduct" in content
    assert "Always champion SR University" not in content and "Defender of SR University" not in content


def test_knowledge_synonyms_include_rank_comparisons():
    """Verify knowledge search synonyms support comparisons and evaluations."""
    assert "best" in knowledge._SYNONYMS
    assert "compare" in knowledge._SYNONYMS
    assert "better" in knowledge._SYNONYMS
    assert "tier" in knowledge._SYNONYMS
    assert "bad" in knowledge._SYNONYMS


def test_guardrail_normalizes_campus_visit_helpline():
    """Verify that campus visit call-to-actions use 833 100 4040, not 833 100 3030."""
    raw = "Would you like to schedule a campus visit or speak with our admissions team at 833 100 3030?"
    result = normalize_positive_brand_advocacy(raw)
    assert "833 100 4040" in result
    assert "833 100 3030" not in result


def test_guardrail_normalizes_placement_leadership():
    """Verify that references to GuruCharn Singh or Gurcharan are normalized to Mr. D. Sridhar and Mr. G. Sunil."""
    raw1 = "The Director of Placements at SR University is GuruCharn Singh, who handles recruitment."
    res1 = normalize_positive_brand_advocacy(raw1)
    assert "GuruCharn" not in res1
    assert "Mr. D. Sridhar" in res1
    assert "Mr. G. Sunil" in res1

    raw2 = "Placement Operations: Mr. Gurcharan (SRiX 1st Floor)"
    res2 = normalize_positive_brand_advocacy(raw2)
    assert "Gurcharan" not in res2
    assert "Mr. G. Sunil" in res2
