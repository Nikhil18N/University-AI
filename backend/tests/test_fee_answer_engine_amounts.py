"""A fee answer quotes only amounts the fee engine produced this turn (Dec 2026).

The live eval caught the model adding fee items itself ("Other fees & exam fee: ₹20,000" for ₹15,000 + ₹5,000).
₹20,000 is a figure somewhere in the fee data, so the old check let it through.
"""
from app.sru_agent import answer_check, fees

ANSWER = (
    "For B.Tech CSE with 85% you get a **25% merit scholarship**.\n\n"
    "- **Tuition (after scholarship):** ₹2,55,000 per year\n"
    "- **Other Fees & Exam Fee:** ₹20,000 (first year)\n"
    "- **One-time enrollment:** ₹5,000\n"
    "- **First-year total payable:** ₹2,80,000\n"
)


def _calc():
    r = fees.calculate_fee("btech_cse", 85)
    assert r["status"] == "ok" and r["first_year_total_payable"] == "₹2,80,000"
    return r


def test_line_with_a_sum_the_engine_did_not_make_is_removed():
    out, problems = answer_check.check(ANSWER, fee_result=_calc(), sources=[])
    assert "₹20,000" not in out
    assert "Other Fees & Exam Fee" not in out
    for kept in ("₹2,55,000", "₹5,000", "₹2,80,000", "25% merit scholarship"):
        assert kept in out
    assert answer_check.NOTE.split("{")[0] not in out  # removed, not flagged
    assert any("₹20,000" in p for p in problems)


def test_engine_amounts_pass_unchanged():
    text = "- **Tuition:** ₹1,27,500 per semester\n- **Other fee:** ₹15,000\n- **Exam fee:** ₹5,000\n"
    out, problems = answer_check.check(text, fee_result=_calc(), sources=[])
    assert out == text and problems == []


def test_amount_the_student_typed_may_be_repeated():
    text = "- **Your budget:** ₹3,00,000\n- **First-year total:** ₹2,80,000\n"
    out, problems = answer_check.check(text, fee_result=_calc(), sources=[], said="my budget is 3,00,000 rs, CSE fee?")
    assert out == text and problems == []


def test_amount_in_running_text_gets_the_note_not_removed():
    text = "Your other fees come to ₹20,000 in the first year."
    out, problems = answer_check.check(text, fee_result=_calc(), sources=[])
    assert out.startswith(text) and "₹20,000" in out
    # ₹20,000 is in the fee data, so running text is left as it was before this change
    assert problems == []


def test_without_a_calculation_this_turn_nothing_changes():
    out, problems = answer_check.check(ANSWER, sources=[])
    assert out == ANSWER and problems == []


def test_salary_figures_are_not_fee_amounts():
    text = "- **Highest package:** ₹44 LPA\n- **First-year total:** ₹2,80,000\n"
    out, problems = answer_check.check(text, fee_result=_calc(), sources=[])
    assert out == text and problems == []


def test_unknown_programme_still_gives_the_application_fee():
    # "What is the application fee?" can reach the calculator with no programme; the fee is the same for all.
    r = fees.calculate_fee("")
    assert r["status"] == "unknown_program"
    assert r["application_fee"] == fees.calculate_fee("btech_cse", 85)["application_fee"] == "₹1,100"
