"""Details are asked for in forms only (Dec 2026).

The student's name, mobile number, marks, rank and board are never asked for in plain text: the reply says
"in the form below" and the matching form card is attached. This module is the one place that decides which
form goes with a reply, for replies the code writes and for the model's replies (a safety net, so a model
reply that still asks in text gets the form under it).

Cards:
- ``contact_details_form``: name and/or 10-digit mobile. The chat shows its contact form; a browser that
  already holds the details sends them again by itself and repeats the question once (docs/85).
- ``counsellor_board_selection`` / ``counsellor_marks_input``: the existing academic step cards.
"""
from __future__ import annotations

import re

CONTACT_CARD = "contact_details_form"

# A reply asking the student to type their name or number ("please share your full name and mobile number").
_ASKS_CONTACT = re.compile(
    r"\b(?:share|send|tell\s+me|give\s+me|provide|type|enter|need|may\s+i\s+have|what\s+is|what's)\b[^.?!\n]{0,60}"
    r"\b(?:full\s+name|your\s+name|mobile(?:\s+number)?|phone(?:\s+number)?|contact\s+number|whatsapp\s+number"
    r"|10-digit)\b",
    re.I,
)
# A reply asking which board ("Share your board name and percentage").
_ASKS_BOARD = re.compile(
    r"\bwhich\s+board\b|\b(?:share|send|tell\s+me|give\s+me|provide|enter|type)\b[^.?!\n]{0,40}\bboard\b", re.I)
# A reply asking for marks, a percentage or an entrance rank ("EAPCET rank or intermediate percentage").
_ASKS_SCORE = re.compile(
    r"\b(?:what|which|share|send|tell\s+me|give\s+me|provide|enter|type|need)\b[^.?!\n]{0,70}"
    r"\b(?:marks|percentage|score|aggregate|rank|percentile|cgpa|gpa)\b",
    re.I,
)
_ACADEMIC_CARDS = {"counsellor_marks_input", "counsellor_board_selection", "academic_details_form",
                   "fee_scholarship_form", "counsellor_stage_selection"}


def contact_form_card(profile: dict | None = None, *, reason: str = "question") -> dict:
    """The contact form card, naming only what is still missing."""
    profile = profile or {}
    digits = re.sub(r"\D", "", str(profile.get("phone") or ""))
    missing = [k for k, ok in (("name", len(str(profile.get("name") or "").strip()) >= 2),
                               ("phone", len(digits) >= 10)) if not ok] or ["name", "phone"]
    return {"type": CONTACT_CARD, "missing": missing, "reason": reason}


def contact_gate_text(profile: dict | None, bad_digits: int = 0, pending: bool = False) -> str:
    """What the gate says above the contact form: what is missing, and that the answer follows."""
    profile = profile or {}
    has_name = len(str(profile.get("name") or "").strip()) >= 2
    has_phone = len(re.sub(r"\D", "", str(profile.get("phone") or ""))) >= 10
    after = " I'll answer your question right after." if pending else ""
    if bad_digits and not has_phone:
        return (f"That number has {bad_digits} digits, so it doesn't look like a mobile number. Please enter your "
                f"10-digit mobile number{'' if has_name else ' and your full name'} in the form below." + after)
    if not has_name and not has_phone:
        return ("Before I can help, please fill in your full name and 10-digit mobile number in the form below, and "
                "I'll take it from there.")
    if not has_name:
        return "Please add your full name in the form below, and I'll take care of that right away."
    return "Please add your 10-digit mobile number in the form below, and I'll take care of that right away."


def asks_contact(text: str) -> bool:
    return bool(_ASKS_CONTACT.search(text or ""))


def forms_for_reply(text: str, cards: list, profile: dict | None = None) -> list:
    """The form cards a reply needs because it asks for details: contact, board, marks/rank.

    Only what is still unknown is asked; nothing is added when a matching card is already there."""
    profile = profile or {}
    out = list(cards or [])
    types = {c.get("type") for c in out if isinstance(c, dict)}
    name_ok = len(str(profile.get("name") or "").strip()) >= 2
    phone_ok = len(re.sub(r"\D", "", str(profile.get("phone") or ""))) >= 10
    if CONTACT_CARD not in types and asks_contact(text) and not (name_ok and phone_ok):
        out.append(contact_form_card(profile, reason="action"))
    if types & _ACADEMIC_CARDS:
        return out
    from app.services.card_service import build_counsellor_board_card

    from . import fee_intake
    has_score = profile.get("percent") is not None or profile.get("raw_marks") is not None
    if _ASKS_BOARD.search(text or "") and not profile.get("board_key") and not profile.get("board"):
        card = build_counsellor_board_card()
        card.update(title="Which board did you study under?", subtitle=None, step_label="Your board")
        out.append(card)
        return out   # one form at a time: the marks follow the board
    if _ASKS_SCORE.search(text or "") and not has_score:
        b_key = profile.get("board_key")
        max_m = fee_intake.get_max_marks(b_key, profile.get("academic_stage") or "completed") if b_key else None
        card = {"type": "counsellor_marks_input", "title": "Enter your marks", "max_marks": max_m,
                "step_label": "Your marks",
                "hint": "Enter your Intermediate marks or percentage. An entrance rank can be added after."}
        if b_key:
            card["board_key"] = b_key
        out.append(card)
    return out
