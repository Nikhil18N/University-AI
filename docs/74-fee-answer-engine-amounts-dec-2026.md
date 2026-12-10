# Fee answers quote only the fee engine's amounts (Dec 2026)

## What went wrong
The live eval item `tool-with-marks` ("I got 85% in intermediate. Calculate my B.Tech CSE fee.") failed on main
and on every PR. The calculator was right, but the model grouped fee items and wrote its own sum, for example:

    - **Other Fees & Exam Fee:** ₹20,000 (first year)

₹20,000 is ₹15,000 + ₹5,000. The calculator never produced it. The self-check (`answer_check.check`) let it
through because ₹20,000 appears somewhere in the fee data for another programme. Running it locally on
`gemini-3.5-flash-lite` reproduced it 3 of 3 times. Changing the prompt or the tool note didn't fix it: the model
still did it in 2 to 3 runs out of 8, writing ₹20,000, ₹25,000 or ₹10,000.

## Fix
- `answer_check.check(..., fee_result=..., said=...)`: when a fee was calculated this turn, a **list line** that
  quotes a rupee amount found nowhere in that calculation, this turn's evidence, or the student's own message is
  removed. The fee card beside the answer already lists every item with the engine's amounts. An amount in
  running text keeps the old behaviour (the "couldn't verify" note when it is not in the fee data either).
- `agent.py`: streamed lines are checked against this turn's calculation (`_turn_fee_result`) before they are
  shown, so a removed line never flashes on screen. The final check and the timeout tail use it too.
- `fees.calculate_fee`: an `unknown_program` result also carries the application fee. It is the same for every
  programme, so "What is the application fee?" can be answered from the tool result.

## Evidence
- `backend/tests/test_fee_answer_engine_amounts.py` (7 tests).
- Real model, `tool-with-marks` 8 times: 8 of 8 passed. The check removed a made-up line in 3 of them.
- Full PR subset with the stream-cut fix (`docs/73`) merged in: gate PASSED with 0 wrong fee amounts.

## Follow-up: running text and lakh figures (PR #107)
The live eval failed `fee-btech-cse` ("What is the fee for B.Tech CSE?") once: the answer quoted a rupee amount the
calculation did not produce, and the self-check let it through. Three gaps were left open by the fix above:
- an amount in **running text** was only checked against all of the fee data, so a made-up sum such as ₹20,000
  passed when it sat in a sentence rather than a list line;
- a list line's amount counted as verified when it appeared in a **handbook passage** or other evidence, which is
  not the calculator's output;
- a fee written in **lakhs** ("₹14.8 lakh") was never checked at all (lakh figures were treated like salaries).

Now, when a fee was calculated this turn, `answer_check.check(..., fee_sources=...)` allows only amounts from the
calculation, the turn's other fee-engine results (fee note, `compare_programs`, `get_special_concessions`, ...),
single fee heads from the circular (other fee, bus, hostel rooms; not the ₹10,000 deposit) and numbers the student typed:
- a lakh figure that is an engine amount (to the thousand) is written out exactly ("₹14.84 lakh" -> ₹14,84,000);
  a rougher or unknown one is treated as made up;
- a list line or a sentence with a made-up amount is removed (the fee card shows every item); if nothing would be
  left, the answer keeps the "couldn't verify" note instead;
- salaries and funding ("₹51 LPA", "₹76+ Cr", "₹1.25L/month") are still not fee amounts.

Tests: `backend/tests/test_fee_answer_engine_amounts.py` (13 tests). Real model after the fix: 4 fee answers, one
made-up line (₹20,000) removed; a ₹10,000 "enrollment + exam fee" sum seen in another run is now removed too
(the hostel electricity deposit, also ₹10,000, is not counted as a fee head).
