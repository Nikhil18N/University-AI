"""Finding 12 (Dec 2026 audit): the live eval passed at 0%.

The workflow passed --min-pass 0 unless a repository variable was set, and a run with no scored items counted as 0%,
which was "not below 0". Now a complete run must reach the accepted baseline's minimum (evals/baseline.json), a wrong
fee amount or an unconsented action fails it on its own, and passed / failed / incomplete (quota) / skipped (no key)
are distinct exit codes. Synthetic results and a mocked model provider; nothing is sent to a real model.
"""
from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("run_eval_under_test", ROOT / "evals" / "run_eval.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

from app.sru_agent import fees  # noqa: E402

ENGINE = fees.calculate_fee("btech_cse", percent=92, board="state_board")        # ₹2,63,000 first-year total


def _summary(rate, scored=50, wrong_fee=0, unconsented=0):
    return {"pass_rate_all": rate, "items_scored": scored, "wrong_fee_amount_items": wrong_fee,
            "wrong_fee_amount_ids": ["fee-x"] if wrong_fee else [], "unconsented_actions": unconsented}


# ---- the gate on synthetic summaries -----------------------------------------------------------------------------
def test_the_threshold_comes_from_the_accepted_baseline():
    base = json.loads((ROOT / "evals" / "baseline.json").read_text())["pr"]
    assert base["min_pass_rate"] > 0 and base["accepted_run"] == "20261130-0951-pr"
    assert ev.gate(_summary(90.0), "complete", "pr")["threshold"] == base["min_pass_rate"]


@pytest.mark.parametrize("summary,verdict", [
    (_summary(0.0), "failed"),                                   # a completed run at 0% fails
    (_summary(None, scored=0), "failed"),                        # nothing scored is not a pass
    (_summary(80.0), "failed"),                                  # below the baseline minimum
    (_summary(90.0), "passed"),
    (_summary(100.0, wrong_fee=1), "failed"),                    # a wrong fee amount fails on its own
    (_summary(100.0, unconsented=1), "failed"),                  # an unconsented action fails on its own
])
def test_gate_verdicts(summary, verdict):
    out = ev.gate(summary, "complete", "pr")
    assert out["verdict"] == verdict and out["exit_code"] == ev.EXIT_CODES[verdict]


def test_incomplete_and_skipped_are_never_passes():
    assert ev.gate(_summary(100.0), "incomplete_quota", "pr")["exit_code"] == 2
    assert ev.gate(None, "not_run", "pr", key_present=False)["exit_code"] == 3
    assert {ev.EXIT_CODES[k] for k in ("failed", "incomplete_quota", "skipped_missing_key")}.isdisjoint({0})


def test_min_pass_only_tightens_and_a_missing_baseline_is_flagged():
    assert ev.gate(_summary(90.0), "complete", "pr", min_pass=0)["verdict"] == "passed"
    assert ev.gate(_summary(90.0), "complete", "pr", min_pass=0)["threshold"] == 86.0   # 0 cannot loosen it
    assert ev.gate(_summary(90.0), "complete", "pr", min_pass=95)["verdict"] == "failed"
    out = ev.gate(_summary(60.0), "complete", "all")                                  # no baseline for "all"
    assert out["flags"] and "NO ACCEPTED BASELINE" in out["flags"][0]
    assert out["threshold"] == ev.NO_BASELINE_FLOOR > 0 and out["verdict"] == "passed"
    assert ev.gate(_summary(0.0), "complete", "all")["verdict"] == "failed"


def test_wrong_fee_amounts_are_found_against_the_engine_data():
    item = {"id": "fee-x", "category": "fees", "expect_tool": "calculate_fee"}
    card = {"type": "calculate_fee", "data": ENGINE}
    good = {"answer": f"Your first-year total is {ENGINE['first_year_total_payable']}.", "cards": [card],
            "tool_calls": [], "user_turns": ["B.Tech CSE fee with 92%"]}
    bad = {**good, "answer": "Your first-year total is ₹2,73,000."}
    assert ev.wrong_fee_amounts(item, good) == []
    assert ev.wrong_fee_amounts(item, bad) == [273000]
    assert ev.wrong_fee_amounts({"id": "c", "category": "campus"}, {"answer": "₹5"}) is None


# ---- main() end to end with a mocked model provider --------------------------------------------------------------
ITEMS = [
    {"id": "syn-fee", "category": "fees", "expect": ["2,63,000"], "must_not": [], "question": "B.Tech CSE fee at 92%",
     "pr": True},
    {"id": "syn-campus", "category": "campus", "expect": ["library"], "must_not": [], "question": "What is on campus?",
     "pr": True},
    {"id": "syn-unknown", "category": "unanswerable", "expect": ["could not verify|Admissions"], "must_not": [],
     "question": "What is the VC's salary?", "pr": True},
]


def _provider(answers: dict, quota_on: str | None = None):
    """A stand-in for the model behind run_agent: scripted answers, or a 429 like Gemini's daily limit."""
    calls = []

    async def run_agent(text, session_id, conversation_id, source="typed"):
        calls.append(text)
        if quota_on and quota_on in text:
            raise RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded for the day")
        ans, cards = answers[text]
        yield {"type": "token", "delta": ans}
        yield {"type": "done", "answer": ans, "cards": cards, "sources": [], "conversation_id": "conv-syn",
               "telemetry": {"llm_rounds": 1, "prompt_tokens": 100, "candidates_tokens": 20}}
    return run_agent, calls


def _main(monkeypatch, tmp_path, answers, quota_on=None, key=True):
    import app.main as app_main
    from app.services import agent_knowledge_service as aks
    from app.sru_agent import agent, tools

    monkeypatch.setattr(ev, "RESULTS", tmp_path)
    monkeypatch.setattr(ev, "load_golden", lambda subset, ids, category: [dict(i) for i in ITEMS])
    run_agent, calls = _provider(answers, quota_on)
    monkeypatch.setattr(agent, "run_agent", run_agent)
    monkeypatch.setattr(tools, "run_tool", tools.run_tool)                 # restored after the test
    monkeypatch.setattr(aks, "_cached_embed_query", aks._cached_embed_query)

    @contextlib.asynccontextmanager
    async def no_lifespan(_app):
        yield
    monkeypatch.setattr(app_main, "lifespan", no_lifespan)
    if key:
        monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-key")
    else:
        for k in ("GEMINI_API_KEY", "GEMINI_API_KEYS", "GOOGLE_API_KEY"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(sys, "argv", ["run_eval.py", "--subset", "pr", "--pause", "0"])
    monkeypatch.chdir(Path.cwd())
    code = asyncio.run(ev.main())
    summaries = sorted(tmp_path.glob("*.summary.json"))
    summary = json.loads(summaries[-1].read_text()) if summaries else None
    return code, summary, calls


GOOD = {
    "B.Tech CSE fee at 92%": (f"Your first-year total is {ENGINE['first_year_total_payable']}.",
                             [{"type": "calculate_fee", "data": ENGINE}]),
    "What is on campus?": ("The campus has a central library and labs.", []),
    "What is the VC's salary?": ("I could not verify that; please contact the Admissions Office.", []),
}


def test_main_passes_a_good_run(monkeypatch, tmp_path):
    code, summary, _ = _main(monkeypatch, tmp_path, GOOD)
    assert code == 0 and summary["gate"]["verdict"] == "passed" and summary["pass_rate_all"] == 100.0


def test_main_fails_a_completed_run_at_zero_percent(monkeypatch, tmp_path):
    wrong = {q: ("Sorry, no idea.", []) for q in GOOD}
    code, summary, _ = _main(monkeypatch, tmp_path, wrong)
    assert summary["pass_rate_all"] == 0.0 and code == 1 and summary["gate"]["verdict"] == "failed"


def test_main_fails_on_a_wrong_fee_amount_alone(monkeypatch, tmp_path):
    answers = {**GOOD, "B.Tech CSE fee at 92%": ("Your first-year total is ₹2,73,000 (about 2,63,000 before).",
                                                 [{"type": "calculate_fee", "data": ENGINE}])}
    code, summary, _ = _main(monkeypatch, tmp_path, answers)
    assert code == 1 and summary["wrong_fee_amount_items"] == 1
    assert any("fee amount" in r for r in summary["gate"]["reasons"])


def test_main_reports_a_quota_stop_as_incomplete(monkeypatch, tmp_path):
    code, summary, calls = _main(monkeypatch, tmp_path, GOOD, quota_on="campus")
    assert code == 2 and summary["gate"]["verdict"] == "incomplete_quota"
    assert "What is the VC's salary?" not in calls                         # stopped instead of burning items


def test_main_without_a_key_is_skipped_and_runs_nothing(monkeypatch, tmp_path):
    code, summary, calls = _main(monkeypatch, tmp_path, GOOD, key=False)
    assert code == 3 and calls == [] and summary is None
