# 83. Programme buttons, the UG / PG switch, and fees only for what was asked (Dec 2026)

Source: a real beta chat (stored only outside the repository; no student data here) and the owner's review.

## What went wrong
| Seen in the chat | Cause |
|---|---|
| "View UG programmes" / "View PG programmes" gave a long bullet list, and tapping between them answered "As I shared just above…" | The list was a hard-coded text (`_UG_PDF_PROGRAMS`), and the repeat guard in `agent._say` replaces a long reply that matches a recent one |
| "Explore UG programmes" went to the model instead of the list | A regex grouping bug in `dialogue._EXPLORE_PROGRAMS` |
| Typed "which programmes do you offer" got a typed list | The model had no tool that shows the buttons |
| "Hostel fees" showed a B.Tech CSE fee card next to a hostel table, and later steps said "your B.Tech CSE scholarship" | The model passed `program="B.Tech CSE"` to `calculate_fee`; the student never named CSE, but the tool used and saved it |
| One reply gave an AC room price that is not in the fee data | No grounded answer for a hostel-only question |

## Programmes are buttons again (`programme_catalogue` card)
- `card_service.build_programme_catalogue_card(level)` builds one card per level from `fees.load_data()["programs"]`
  (the fee circular data, the single source): programmes grouped by area of study, a count, the academic year, and
  a `switch` to the other level. It never contains fees.
- A tap sends the programme's official name; `fees.find_program` resolves every name back to its key (tested).
- The reply text is one short line; the list is never typed out, so the repeat guard cannot loop UG ↔ PG.
- Frontend: `ProgrammeCatalogueCard.tsx` (areas as an accordion, all open when there are 8 or fewer programmes,
  44px buttons, two columns from 720px, UG / PG segmented switch with `aria-pressed`, focus outlines, dark mode,
  reduced motion).
- Card shape (in the chat response `cards` list; new card type, no API or schema change otherwise):

  ```json
  {"type": "programme_catalogue", "level": "ug", "academic_year": "2027-28",
   "title": "Undergraduate (UG) programmes", "subtitle": "Tap a programme to see its eligibility, fees, curriculum and placements.",
   "count": 21, "groups": [{"label": "Engineering (B.Tech)", "programs": [{"key": "btech_cse", "name": "B.Tech CSE (...)"}]}],
   "switch": {"level": "pg", "label": "Postgraduate (PG)", "message": "View PG programmes"}}
  ```
- The UG / PG switch is only inside the card (it sends "View PG programmes" / "View UG programmes"). There is no
  second "View PG / UG programmes" chip under the card (removed after the first production check, Dec 2026).
- The model gets the same card through the `show_programmes` tool (level from the tool argument, the message or the
  conversation; with no level it shows the UG / PG choice). The prompt says: show the buttons, never type the list.

## A programme the student did not choose is never used (fee and eligibility)
- `tools._program_grounded`: a programme the model passes to `calculate_fee` or `check_eligibility` is used only when
  the student named it (this message or an earlier one, including a button tap) or it is the programme this
  conversation / their saved details are about. Otherwise it is dropped and logged as `fee_or_eligibility.program`
  (`dropped_args` telemetry), like invented marks since v4.19 (P0-2).
- `remember_student_details` no longer saves a `program_interest` the student never named.
- Course information (`get_program_info`) may still be looked up for any programme: it shows no card and saves nothing.

## Hostel or bus on their own
- `calculate_fee` with no chosen programme and a hostel or bus question returns `status: "component_only"` with the
  room fees, the electricity deposit and the bus fee from the data, and tells the model to answer only that charge.
  No fee card is shown for it.
- "Hostel fees" still goes to the model (no new keyword answer): the turn shows the one hostel fee card from the data
  (each room, the deposit, "the Admissions Office confirms room fees"), and if the model reaches for `calculate_fee`
  with a programme the student never chose, the tool drops it and returns the hostel / bus charges only, so no
  programme fee card appears. The prompt says: hostel / bus alone -> only that charge.
- The bus fee answer (`quick_facts._transport`, since v4.19) is unchanged.

## Tests
- `backend/tests/test_v4151_chart_and_multi.py`: UG / PG cards, every button resolves, no fees, the switch, no loop
  (UG → PG → UG → PG), "Explore UG programmes", the `show_programmes` tool.
- `backend/tests/test_v420_fee_component_grounding.py`: assumed programme dropped, named / earlier / active programme
  used, hostel-only and bus-only answers, eligibility, the "Hostel fees" chat turn with a model that passes B.Tech
  CSE on its own (one hostel card, no CSE card, the tool answers `component_only`).
- `backend/tests/test_v419_tool_arg_grounding.py`: an unnamed `program_interest` is not saved.

Prompt version 2026-12-11.2. App version 4.20.1-beta.1.
