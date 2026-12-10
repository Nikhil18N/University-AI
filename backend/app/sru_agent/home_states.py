"""The approved list of home states for hostel personalization (docs/74).

28 states, 8 union territories and "Outside India": nothing else is ever stored. Values are kept as the
canonical name ("Telangana", "Outside India") in the student's profile and on their lead.

Two ways a state is read from a student:
  * normalize(text): a whole answer that should BE a state (the form's value, a reply to "which state are you
    from?"). Accepts names, codes, abbreviations, old names and small misspellings ("telengana", "TS", "Orissa").
  * find_in_text(message): a state the student states about themselves inside a longer message ("I'm from
    Kerala", "we live in Pune, Maharashtra", "my home state is Goa"). Only an explicit statement counts: a state
    merely mentioned ("is Kerala far?", "Telangana EAPCET rank") is never taken as the student's home state.

Nothing here infers language, religion, food, finances or culture from a state (spec section 3).
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

OUTSIDE_INDIA = "Outside India"
UNIVERSITY_STATE = "Telangana"   # SR University, Warangal


@dataclass(frozen=True)
class HomeState:
    code: str
    name: str
    kind: str            # "state" | "union_territory" | "outside_india"
    aliases: tuple[str, ...] = ()


_STATES = (
    HomeState("AP", "Andhra Pradesh", "state", ("andhra", "a.p", "andra pradesh", "andhra pradesh state")),
    HomeState("AR", "Arunachal Pradesh", "state", ("arunachal",)),
    HomeState("AS", "Assam", "state", ()),
    HomeState("BR", "Bihar", "state", ()),
    HomeState("CG", "Chhattisgarh", "state", ("chattisgarh", "chhatisgarh", "chattisgad", "ct")),
    HomeState("GA", "Goa", "state", ()),
    HomeState("GJ", "Gujarat", "state", ("gujrat",)),
    HomeState("HR", "Haryana", "state", ()),
    HomeState("HP", "Himachal Pradesh", "state", ("himachal",)),
    HomeState("JH", "Jharkhand", "state", ("jarkhand",)),
    HomeState("KA", "Karnataka", "state", ("karnatak",)),
    HomeState("KL", "Kerala", "state", ("keralam",)),
    HomeState("MP", "Madhya Pradesh", "state", ("m.p",)),
    HomeState("MH", "Maharashtra", "state", ("maharastra", "maharashtr")),
    HomeState("MN", "Manipur", "state", ()),
    HomeState("ML", "Meghalaya", "state", ()),
    HomeState("MZ", "Mizoram", "state", ()),
    HomeState("NL", "Nagaland", "state", ()),
    HomeState("OD", "Odisha", "state", ("orissa", "or")),
    HomeState("PB", "Punjab", "state", ()),
    HomeState("RJ", "Rajasthan", "state", ()),
    HomeState("SK", "Sikkim", "state", ()),
    HomeState("TN", "Tamil Nadu", "state", ("tamilnadu", "tamil nadu state")),
    HomeState("TG", "Telangana", "state", ("ts", "tg", "telengana", "telangana state", "telanagana")),
    HomeState("TR", "Tripura", "state", ()),
    HomeState("UP", "Uttar Pradesh", "state", ("u.p",)),
    HomeState("UK", "Uttarakhand", "state", ("uttaranchal", "uttrakhand", "ut")),
    HomeState("WB", "West Bengal", "state", ("bengal",)),
    HomeState("AN", "Andaman and Nicobar Islands", "union_territory",
              ("andaman", "andaman nicobar", "andaman & nicobar", "andaman and nicobar", "a&n")),
    HomeState("CH", "Chandigarh", "union_territory", ()),
    HomeState("DH", "Dadra and Nagar Haveli and Daman and Diu", "union_territory",
              ("dadra", "dadra and nagar haveli", "daman", "diu", "daman and diu", "dnh", "dnhdd")),
    HomeState("DL", "Delhi", "union_territory", ("new delhi", "nct of delhi", "nct delhi")),
    HomeState("JK", "Jammu and Kashmir", "union_territory",
              ("jammu", "kashmir", "j&k", "jammu & kashmir", "jammu kashmir")),
    HomeState("LA", "Ladakh", "union_territory", ("leh",)),
    HomeState("LD", "Lakshadweep", "union_territory", ()),
    HomeState("PY", "Puducherry", "union_territory", ("pondicherry", "pondy")),
    HomeState("OUTSIDE_INDIA", OUTSIDE_INDIA, "outside_india",
              ("outside india", "abroad", "international", "foreign", "not in india", "overseas", "nri",
               "another country", "other country", "outside of india")),
)

# Two-letter codes that are also ordinary words are accepted only as a whole answer, in capitals ("OR", "UT").
_WORD_CODES = {"OR", "UT", "CT", "UP", "AS", "GA", "HP", "UK", "AN", "LA", "ML", "MP", "PB", "NL", "AR", "TR"}

ALL: tuple[HomeState, ...] = tuple(sorted(_STATES[:-1], key=lambda s: s.name)) + (_STATES[-1],)
BY_NAME = {s.name: s for s in ALL}
BY_CODE = {s.code: s for s in ALL}



def _key(text: str) -> str:
    t = (text or "").lower().replace("&", " and ")
    t = re.sub(r"[^a-z.\s]", " ", t)
    t = re.sub(r"\b(?:the|state\s+of|ut\s+of)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip(" .")


_LOOKUP: dict[str, HomeState] = {}
for _s in ALL:
    _LOOKUP[_key(_s.name)] = _s
    for _a in _s.aliases:
        _LOOKUP.setdefault(_key(_a), _s)
    if len(_s.code) == 2 and _s.code not in _WORD_CODES:   # "AP", "TN", "KA" inside a sentence too
        _LOOKUP.setdefault(_s.code.lower(), _s)
_FUZZY_KEYS = [k for k in _LOOKUP if len(k) >= 5]


def options() -> list[dict]:
    """The form's options: states and union territories alphabetically, then Outside India."""
    return [{"code": s.code, "name": s.name, "kind": s.kind} for s in ALL]


def by_name(name: str | None) -> HomeState | None:
    return BY_NAME.get(name or "")


def normalize(text: str | None) -> HomeState | None:
    """A whole answer that should be a state: a name, code, alias or a small misspelling. None if it is not one."""
    raw = (text or "").strip()
    if not raw or len(raw) > 60:
        return None
    if raw.upper() in BY_CODE and (raw.upper() not in _WORD_CODES or raw.isupper()):
        return BY_CODE[raw.upper()]
    key = _key(raw)
    if not key:
        return None
    hit = _LOOKUP.get(key)
    if hit and not (len(key) <= 2 and key.upper() in _WORD_CODES and not raw.isupper()):
        return hit
    # "telanganaa", "karnatka", "west bangal": one close match among the longer names
    close = difflib.get_close_matches(key, _FUZZY_KEYS, n=2, cutoff=0.84)
    if close and (len(close) == 1 or _LOOKUP[close[0]] == _LOOKUP[close[1]]):
        return _LOOKUP[close[0]]
    return None


# An explicit statement about where the student (or their child) is from. Each pattern captures the words that
# should name the state; those words are then matched with normalize() (whole or the last few words).
_CUE = re.compile(
    r"(?:\b(?:i\s*(?:'?\s*a?m|\s+am)|we\s*(?:'?\s*re|\s+are)|(?:my\s+)?(?:son|daughter|child|kid|ward)\s+is|"
    r"he\s+is|she\s+is|i'm|im)\s+(?:originally\s+|actually\s+|basically\s+)?(?:from|frm)\s+"
    r"|\b(?:i|we)\s+(?:live|stay|reside)\s+in\s+"
    r"|\b(?:i|we)\s+(?:belong|hail)\s+(?:to|from)\s+"
    r"|\b(?:my|our|his|her)\s+(?:home\s+state|native(?:\s+(?:place|state))?|state|hometown|home\s+town)\s+"
    r"(?:is|was)\s+"
    r"|\bhome\s+state\s*[:\-]\s*"
    r"|\bcoming\s+from\s+"
    r"|\bnative\s+of\s+)"
    r"(?P<what>[a-z&.\s,]{2,60})",
    re.IGNORECASE,
)
# Hindi / Telugu (romanized): "main Bihar se hoon", "memu Kerala nundi", "nenu AP nunchi vachanu"
_CUE_AFTER = re.compile(
    r"\b(?:main|mai|hum|ham|nenu|memu|maadi|madi)\s+(?P<what>[a-z&.\s]{2,40}?)\s+"
    r"(?:se\s+(?:hoon|hu|hun|hain|aaye|aaya|aayi)|nundi|nunchi|nunci|state\s+nundi|ki\s+chendina)\b",
    re.IGNORECASE,
)
_STOP_AT = re.compile(r"\s+(?:and|but|so|because|,|\.|who|where|i|we|my|is|are|can|will|what|which|how|do|does)\b"
                      r"|[,.;!?]", re.IGNORECASE)


def _state_in_phrase(phrase: str) -> HomeState | None:
    """'Pune, Maharashtra and I want...' -> Maharashtra. Tries the phrase up to the first break, then the last
    one to four words before it (a city before the state), never a fuzzy guess on a long phrase."""
    phrase = (phrase or "").strip()
    pieces = [p.strip() for p in re.split(r"[,;]", phrase) if p.strip()][:3]
    for piece in pieces:
        head = _STOP_AT.split(" " + piece, maxsplit=1)[0].strip()
        words = head.split()
        for n in range(min(5, len(words)), 0, -1):
            cand = " ".join(words[:n])
            hit = _LOOKUP.get(_key(cand))
            if hit:
                return hit
        if words and len(" ".join(words[:3])) >= 5:
            close = difflib.get_close_matches(_key(" ".join(words[:2])), _FUZZY_KEYS, n=1, cutoff=0.86) or \
                difflib.get_close_matches(_key(words[0]), _FUZZY_KEYS, n=1, cutoff=0.86)
            if close:
                return _LOOKUP[close[0]]
    return None


_NOT_STATE_CONTEXT = re.compile(r"\b(?:eapcet|board|ssc|inter(?:mediate)?|syllabus|quota|university|college|"
                                r"school|polytechnic)\b", re.IGNORECASE)


def find_in_text(message: str | None) -> HomeState | None:
    """The home state the student states in this message, or None. Explicit statements only."""
    text = (message or "").strip()
    if not text:
        return None
    for rx in (_CUE, _CUE_AFTER):
        for m in rx.finditer(text):
            what = m.group("what")
            # "I'm from Telangana board" / "from AP EAPCET": the state of an exam or board, not of the student
            tail = text[m.start("what"):m.start("what") + len(what) + 20]
            hit = _state_in_phrase(what)
            if hit and not _NOT_STATE_CONTEXT.search(tail.split(",")[0]):
                return hit
    return None


def category(state: HomeState | str | None) -> str | None:
    """'home' (Telangana, where the university is), 'out_of_state' or 'international'."""
    s = state if isinstance(state, HomeState) else by_name(state) if state else None
    if s is None:
        return None
    if s.kind == "outside_india":
        return "international"
    return "home" if s.name == UNIVERSITY_STATE else "out_of_state"


# Greeting words the welcome MAY use, once, for a few states (spec examples). They are offered to the model as an
# option, never required, and never used to assume the student's language.
GREETING_CUES = {
    "Telangana": "Namaskaram", "Andhra Pradesh": "Namaskaram", "Maharashtra": "Namaskar",
    "Tamil Nadu": "Vanakkam", "Karnataka": "Namaskara", "Kerala": "Namaskaram",
}
