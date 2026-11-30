"""v4.19 (P0-4): keyword retrieval recall on the golden set, typo tolerance, and the plagiarism-software wording.

The keyword index is one half of the hybrid search (the other half is the vector index, measured by the real-model
eval). This test needs no model and no network.
"""
import json
import re
from pathlib import Path

import pytest

from app.sru_agent import knowledge

ROOT = Path(__file__).resolve().parents[2]
HANDBOOK = ROOT / "backend" / "data" / "handbook"
# Known keyword-only misses, answered through the vector index or a structured answer (see docs/52):
# Telugu / Hindi script (no shared words), "How big is the campus?" (no shared word with "170+ acres"), and two
# items whose fact is written as a formula or a short label.
KNOWN_MISSES = {"ml-te-campus", "ml-te-meals", "ml-hi-package", "ml-hi-vc", "campus-size", "acad-cgpa-pct", "plc-cell"}


@pytest.fixture(scope="module", autouse=True)
def _load():
    knowledge.reload(HANDBOOK)


def _golden():
    rows = [json.loads(l) for l in (ROOT / "evals/golden/golden_v1.jsonl").read_text(encoding="utf-8").splitlines() if l]
    return [r for r in rows if r.get("source") and r.get("question")
            and r["category"] not in ("unanswerable", "security", "fees", "tools")]


def _fact_found(item):
    pats = [p for p in item["expect"] if p != "₹|Rs\\.?|INR"]
    return any(all(re.search(p, h["text"], re.I) for p in pats) for h in knowledge.search(item["question"], k=6))


def test_keyword_recall_on_the_golden_set():
    items = _golden()
    missed = sorted(i["id"] for i in items if not _fact_found(i))
    unexpected = set(missed) - KNOWN_MISSES
    assert not unexpected, f"new keyword-retrieval misses: {sorted(unexpected)}"
    recall = 1 - len(missed) / len(items)
    assert recall >= 0.90, f"recall@6 {recall:.2%} ({len(missed)} of {len(items)} missed)"


@pytest.mark.parametrize("question, source", [
    ("wat is the higest pakage", "05_career_and_placement_policy.md"),
    ("librery timigs?", "16_university_library_profile_2025_26.md"),
    ("scholorship for cse", "08_admissions_fees_scholarships_and_eligibility.md"),
])
def test_misspelt_words_find_the_right_file(question, source):
    assert source in [h["source"] for h in knowledge.search(question, k=6)]


def test_typo_correction_only_touches_unknown_words():
    assert knowledge._closest_known("library") is None          # a real handbook word is left alone
    assert knowledge._closest_known("librery") == "library"
    assert knowledge._closest_known("xqzv") is None             # nothing close: nothing invented
    assert knowledge._closest_known("ab") is None               # too short to guess


def test_plagiarism_software_conflict_is_stated_not_resolved():
    """Decision of 30 Nov 2026: keep both sources, separate library software from the mandatory thesis check."""
    phd = (HANDBOOK / "03_phd_and_research_regulations.md").read_text(encoding="utf-8")
    lib = (HANDBOOK / "16_university_library_profile_2025_26.md").read_text(encoding="utf-8")
    for text in (phd, lib):
        assert "Turnitin" in text and "Drill Bit Extreme" in text and "Dean, R&D" in text
    assert "available through the library" in phd and "mandatory for Ph.D. thesis verification" in phd
    assert "used to check Ph.D. theses" not in lib       # the library profile no longer implies it is the thesis check
    hits = knowledge.search("Which plagiarism software is used for Ph.D. theses?", k=4)
    assert any("Turnitin" in h["text"] and "Drill Bit" in h["text"] for h in hits)
