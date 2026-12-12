"""One small card per reply (Dec 2026).

The 11 Dec chat export: replies came with a stack of cards (a topic card, then two videos, then a generic card), so
one answer filled the whole chat window. Every reply now keeps, in the order the turn produced them:

* at most ONE information or media card: the first one. The cards are ordered by how directly they answer the
  message (the card of the tool the model chose for this question, then cards matched on keywords, then topic
  videos), so the first is the answer's own card. An explicit "show me videos" gets the video card from its tool,
  which comes first.
* at most ONE form (the next detail to fill in: marks, board, programme, contact details...);
* status cards (a callback or campus-visit request that was just made, "connecting you to a counsellor", the
  agent's visible plan, the saved profile): these report what happened in this turn and are always kept.

A reply that already has its own table in the text gets no generic table card (`fee_breakdown`, `comparison`):
that would be a second table of the same figures.

`response_builder._done` applies this to every reply, so no path (fast path, model, flow) can add a second card.
"""
from __future__ import annotations

import re

# The next detail to fill in or pick: the student acts on these.
FORMS = frozenset({
    "contact_details_form", "academic_details_form", "home_state_form", "home_away_card",
    "counsellor_board_selection", "counsellor_marks_input", "counsellor_program_selection",
    "counsellor_route_selection", "counsellor_stage_selection", "counsellor_choice",
    "course_selection", "school_selection", "programme_catalogue", "get_special_concessions", "welcome_actions",
})
# What this turn did: always kept.
STATUS = frozenset({
    "request_counsellor_callback", "request_campus_visit_callback", "counsellor_connect", "agent_plan", "profile",
})

# Generic tables matched on keywords: they repeat a table the reply already has.
TABLES = frozenset({"fee_breakdown", "comparison"})
_MD_TABLE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$", re.MULTILINE)


def trim(cards, answer: str | None = None) -> list:
    """The cards one reply shows: the first information/media card, the first form and every status card."""
    kept: list = []
    has_form = has_info = False
    has_table = bool(_MD_TABLE.search(answer or ""))
    for card in cards or ():
        kind = card.get("type") if isinstance(card, dict) else None
        if has_table and kind in TABLES:
            continue
        if kind in STATUS:
            kept.append(card)
        elif kind in FORMS:
            if not has_form:
                has_form = True
                kept.append(card)
        elif not has_info:
            has_info = True
            kept.append(card)
    return kept
