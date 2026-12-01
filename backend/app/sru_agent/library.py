"""The SR University library, shown well (v4.19.3).

A general library question ("Tell me about the library", "How is the library at SRU?") gets a showcase card and a
short, inviting answer from the model. Every number and name on the card is read from the official "University
Library Profile 2025-26" (data/handbook/16_university_library_profile_2025_26.md); nothing is typed here. If a value
can't be read, the card is not shown (never a guessed figure).

A narrow question (timings, plagiarism software, theses, logins) keeps its own answer and gets no card.
"""
from __future__ import annotations

import re
from pathlib import Path

_FILE = Path(__file__).resolve().parents[2] / "data" / "handbook" / "16_university_library_profile_2025_26.md"
SOURCE = "University Library Profile 2025-26"

_LIBRARY = re.compile(r"\blibrar(?:y|ies|ian)\b|\blibr[ae]ry\b|\blibrely\b|\blibraly\b|\bgrandhalayam\b", re.IGNORECASE)
# A narrow library question: answered on its own (quick fact or the model), without the showcase card.
_NARROW = re.compile(r"\b(?:timings?|hours?|when\s+does|open(?:s|ing)?\s+(?:at|time|on|today|now|tomorrow|during|"
                     r"in|till|until|sundays?|saturdays?|weekends?|holidays?)|is\s+(?:the\s+)?library\s+open|"
                     r"clos(?:e|es|ed|ing)|fine|fines|"
                     r"plagiari\w*|turnitin|drill\s*bit|thes[ie]s|shodh\w*|login|password|credentials?|membership\s+form|"
                     r"how\s+many\s+books|due\s+date|renew\w*|lost\s+book)\b", re.IGNORECASE)


def _text() -> str:
    try:
        return _FILE.read_text(encoding="utf-8")
    except OSError:
        return ""


def _find(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return m.group(1).strip() if m else None


_FACTS: dict = {}


def _cache_clear() -> None:
    _FACTS.clear()


def facts() -> dict | None:
    """The showcase facts, read from the library profile; None if any of them can't be read. A successful read is
    kept; a failed one is tried again next time (not cached until a restart)."""
    if _FACTS:
        return dict(_FACTS)
    t = _text()
    got = {
        "sqft": _find(r"plinth area of \*\*[\d,]+ sq\. metres \(([\d,]+) sq\. ft\.\)\*\*", t),
        "volumes": _find(r"\*\*Books\*\*:\s*([\d,]+) volumes", t),
        "titles": _find(r"volumes across \*\*([\d,]+) titles\*\*", t),
        "systems": _find(r"with \*\*(\d+) systems\*\*", t),
        "members": _find(r"\*\*Total membership:\s*([\d,]+)\*\*", t),
        "reading_seats": _find(r"Reading Hall for reference and textbooks\*\* seats \*\*(\d+) members\*\*", t),
        "satisfied": _find(r"\*\*(\d+) percent of users\*\*", t),
        "weekdays": _find(r"^\*\s*\*\*Weekdays\*\*:\s*(.+?)\.?$", t),
        "weekends": _find(r"^\*\s*\*\*Saturdays, Sundays and holidays\*\*:\s*(.+?)\.?$", t),
        "reading_hall": _find(r"^\*\s*\*\*Reading Hall\*\*:\s*(.+?)\.?$", t),
        "newspapers": _find(r"\*\*Newspapers\*\*:\s*(\d+) daily newspapers", t),
        "journals": _find(r"\*\*Print journals \(2026-27\)\*\*:\s*(\d+) journals", t),
    }
    if not all(got.values()):
        return None
    eres = []
    for label, needle in (("IEEE Xplore", "IEEE All-Society Periodicals Package"), ("J-Gate", "**J-Gate"),
                          ("DELNET", "**DELNET"), ("National Digital Library", "National Digital Library of India"),
                          ("Shodhganga", "Shodhganga / Shodhgangotri")):
        if needle in t:
            eres.append(label)
    services = []
    for label, needle in (("RFID issue and return", "RFID** and **barcode"), ("Open-access shelves", "Open Access System"),
                          ("Online catalogue (Web OPAC)", "Web OPAC"), ("Inter-library loan", "Inter-library loan"),
                          ("Book bank", "Book bank facility"), ("Internet and Wi-Fi", "Internet and Wi-Fi")):
        if needle in t:
            services.append(label)
    _FACTS.update({**got, "eresources": eres, "services": services})
    return dict(_FACTS)


def _short_time(span: str) -> str:
    """'8:00 AM to 8:00 PM' -> '8 AM – 8 PM'."""
    return re.sub(r":00\b", "", span).replace(" to ", " – ")


def card() -> dict | None:
    f = facts()
    if not f:
        return None
    return {
        "type": "library_showcase",
        "title": "SR University Library",
        "subtitle": "An open-access library and digital learning hub",
        "stats": [
            {"value": f["volumes"], "label": "Books", "note": f"{f['titles']} titles"},
            {"value": f"{f['sqft']} sq ft", "label": "Library space", "note": "Reading hall, reference & digital"},
            {"value": _short_time(f["reading_hall"]).split(" – ")[-1], "label": "Reading Hall open till",
             "note": f"{f['reading_seats']} seats"},
            {"value": f["systems"], "label": "Digital library systems", "note": "Plus Wi-Fi"},
            {"value": f["members"], "label": "Members", "note": f"{f['newspapers']} daily newspapers"},
            {"value": f"{f['satisfied']}%", "label": "Users satisfied", "note": "Yearly feedback survey"},
        ],
        "hours": [
            {"label": "Weekdays", "value": _short_time(f["weekdays"])},
            {"label": "Weekends & holidays", "value": _short_time(f["weekends"])},
            {"label": "Reading Hall", "value": _short_time(f["reading_hall"])},
        ],
        "eresources": f["eresources"],
        "services": f["services"],
        "source": SOURCE,
    }


def is_overview(message: str | None) -> bool:
    """A general question about the library (not a narrow detail such as timings or plagiarism software)."""
    m = message or ""
    return bool(_LIBRARY.search(m)) and not _NARROW.search(m)


def brief() -> str:
    """For the model: how to answer, next to the card (the card carries the numbers)."""
    return ("- LIBRARY ANSWER: a library card with the numbers, hours and e-resources is shown under your answer. "
            "Open with one inviting sentence about studying there (not the floor area), then 2-3 short bullets that "
            "help the student picture it: open shelves they can browse, a quiet Reading Hall into the evening, IEEE / "
            "J-Gate / DELNET journals on campus. Only these facts; don't repeat the card's numbers; never mention "
            "classification schemes, committees or management.")


def attach(message: str | None, cards: list, scope: str) -> str | None:
    """For a general library question: add the showcase card (once per conversation) and return the answer brief
    for the model; None for any other message."""
    if not is_overview(message):
        return None
    from app.services.card_service import get_session_shown_cards, record_session_card
    built = card()
    if not built:
        return None
    if "library_showcase" not in get_session_shown_cards(scope) and not any(
            isinstance(c, dict) and c.get("type") == "library_showcase" for c in cards):
        cards.append(built)
        record_session_card(scope, "library_showcase")
        return brief()
    return ("- LIBRARY ANSWER: the library card was already shown in this chat; answer what was asked in 2-3 warm "
            "lines from the library facts, without repeating the card's numbers; never mention classification "
            "schemes, committees or management.")


facts.cache_clear = _cache_clear   # tests: forget the cached read
