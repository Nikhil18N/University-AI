# 57 — Library answers: showcase card and an inviting reply (v4.19.3, 1 Dec 2026)

## Before
"Tell me about the library" got a dry list that opened with "3,100 square metres", named the Dewey Decimal
classification and the advisory committee, and left out the standout facts (53,111 books, a Reading Hall open till
10 PM, IEEE / J-Gate / DELNET e-resources).

## Change
* `app/sru_agent/library.py` reads the showcase facts from the official **University Library Profile 2025-26**
  (`data/handbook/16_university_library_profile_2025_26.md`): books and titles, space in sq ft, Reading Hall hours and
  seats, digital-library systems, members, daily newspapers, user satisfaction, opening hours, e-resources and
  services. Nothing is typed in code; if a value can't be read the card is not shown.
* A **general** library question (`library.is_overview`) gets a `library_showcase` card, once per conversation, and the
  model gets a short brief: open with one inviting sentence, then 2-3 bullets (open shelves, a quiet Reading Hall into
  the evening, IEEE / J-Gate / DELNET), no repeated numbers, no classification schemes or committees. Narrow questions
  (timings, plagiarism software, theses, logins) keep their own answers and get no card.
* Frontend `LibraryShowcaseCard` (`Cards.tsx`, `Cards.css`): SRU-blue header with a book icon, six headline numbers,
  an open-hours list, e-resource tags, a services checklist, and the source line. Two columns of numbers on phones;
  dark-mode colours.
* **Answer cache:** the FAQ cache key now carries `PROMPT_VERSION` and `memory.ANSWER_CACHE_VERSION`. Before, a cached
  answer outlived prompt changes (including the admissions-only scope rule of v4.19.2) and new cards. Bump
  `ANSWER_CACHE_VERSION` when answers gain a card or change shape.

## Checked on the real model
"Tell me about the library" → "The university library is a central hub for your academic journey, offering a vast,
open-access environment…" with bullets on open shelves, the Reading Hall and IEEE / J-Gate journals, and the card.
"library timings?" keeps the exact hours answer. A repeat question gets no second card.

## Tests
`tests/test_v419_library_showcase.py`: every card value is in the profile; no card if the profile can't be read;
which questions get the showcase; once per conversation; the cache key carries the versions; a whole turn shows the
card and gives the model the brief.
