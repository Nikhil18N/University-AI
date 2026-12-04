# 67 — Reply language per message, the "couldn't verify" note, repeats and v4.20.0 Beta (4 Dec 2026)

From a review of real chats in the widget.

## What was wrong
| Seen in the chat | Cause |
| --- | --- |
| "yoo bro i just came here by seeing a reel" and "hlo" were answered in Telugu after one Telugu message | The model followed the conversation's earlier language; the prompt only had a general rule. |
| "yoo bro..." got the previous Telugu answer again, almost word for word | Nothing checked that a new message got a new answer. |
| "I couldn't verify this in SR University's official sources..." under a friendly reply and under a campus answer built from verified facts | The note was added whenever a sentence shared a few words with a passage but not its numbers; verified facts were not counted as sources. |
| `[fact.rankings.the_2027_research, 12_strengths_faculty_and_visits_nov2026.md]` shown in an answer | The model cited a fact id and a file name; only `[Pxxxx]` ids were hidden. |
| A lone "Note" heading above "Shall I calculate your personal net fee?" | The model put its closing question in a `> [!NOTE]` callout. |
| No Beta tag on the widget | The version was set to a plain `4.19.0`. |

## What happens now
* **Reply language** (`backend/app/sru_agent/language.py`): every turn the prompt says, in one line at the top of the
  turn context, which language to answer in, worked out from the student's latest message alone:
  Telugu (typed in English letters or in Telugu script) -> Telugu written in English letters, the everyday mix with
  English words (fee, hostel, placements), never Telugu script or formal Telugu; Hindi in English letters ->
  Hinglish; English -> English only, even after Telugu messages. A message with no language of its own ("ok", "92%",
  "MPC", "Telangana State Board") keeps the previous one. Prompt version `2026-12-04.1`.
* **"Couldn't verify" note**: only when the model cites a source for a claim and that source says something else
  (another amount, date or day, or the opposite), and nothing in the answer is supported. Verified facts are sources
  (cited by fact id or file); the note is in the reply language.
* **Citation ids**: `[Pxxxx]`, `[fact.…]` and `[file.md]` references are hidden, also while streaming.
* **Repeats**: if a reply is (nearly) the previous answer while the student said something new, the model is asked
  once more to answer the new message itself; the first reply is kept if that fails.
* **Questions are not notes**: a `> [!NOTE]` that only holds a question is shown as the plain question.
* **Version**: `4.20.0-beta.1` (frontend `version.ts`, `package.json`, backend app version). The widget shows
  "v4.20.0 Beta".

Tests: `backend/tests/test_language_and_answer_quality.py`, `frontend/e2e/version.spec.ts`.
