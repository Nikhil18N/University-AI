# 87. Source tags and tool names are never shown to the student (Dec 2026)

App version 4.20.5-beta.1. Prompt version unchanged. Fixes P1-3 in docs/77.

## What went wrong (11 Dec chat export)

The model puts the id of the passage it used after each sentence, and `citations.strip_markers` removes these ids
before the student sees the reply. It removed only the exact forms `[P3f1c]` (P and 4 hex characters), `[fact.*]`
and `[*.md]`. Students saw:

- `[Pa4253]`, `[Pa4253, Pa835d]`: a real id such as `P4253` with an extra "a", copied from the example id `Pa3f1`
  in the citation rule. It appeared after every row of a hostel fee table.
- `[fee_policy_2027_28.json]`: the fee data file.
- `[find_faculty]`, `[need_marks]`, `[check_eligibility]`: tool and status names (AGENTS.md rule 14: internal tool
  details are never shown).

## The change (`backend/app/sru_agent/citations.py`)

- A passage id is P and 4 to 6 hex characters.
- A cited file may end in `.md`, `.json`, `.txt`, `.csv`, `.yaml`/`.yml`, `.doc`/`.docx` or `.pdf`.
- A snake_case name with at least one underscore (`find_faculty`) counts as an id.
- These are removed from the reply, also while it streams (the unfinished-marker hold-back already covered them).
- The text of a markdown link is never removed: `[apply_online](https://...)` stays a link. Ordinary brackets
  (`[Admissions page]`, `[sru.edu.in]`, `> [!NOTE]`) stay too.

Sources (`citations.select`):

- A mistyped id `Pa4253` is read as `P4253`, so its passage is still checked and cited.
- A tool name or a data file names no passage. Its sentence is matched against the passages like a sentence with no
  id, and a passage is cited only if it supports the sentence, as before.

## Tests

`backend/tests/test_citations.py`: every tag seen in the export is removed; links and ordinary brackets stay; a
mistyped id still cites its passage; a sentence tagged with a tool name still finds its supporting passage.
