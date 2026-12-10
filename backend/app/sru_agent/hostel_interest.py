"""How interested is the student in living in the hostel? (docs/74)

Three levels, read from the WHOLE conversation (the student's messages in order), not from one keyword:
  * exploration   - asking about the hostel: "Does SRU have a hostel?", fees, AC rooms, food, rules.
  * consideration - weighing it: "thinking about the hostel", "should I take the hostel?".
  * confirmed     - a decision or plan: "I am planning to stay in the hostel", "I want to book a hostel room",
                    "admission along with hostel accommodation", "my son will stay in the hostel".
and "not_interested" when the student's latest word on it is a no ("I don't want the hostel", "day scholar").

The text is read clause by clause, so a negation only affects its own clause ("hostel, but not AC" is still a
hostel plan), a question about fees is never a decision, a parent speaking for their child counts, and an answer in
a later message ("yes, I'll stay there") is read with the hostel talk just before it. Romanized Hindi and Telugu
commitment phrases are understood too. The model can also note its own reading through the note_hostel_interest
tool; `combine` merges the two (an explicit no always wins).

Only a CONFIRMED interest leads to the home state form or the "Home Away From Home" card (decide()).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

LEVELS = ("none", "exploration", "consideration", "confirmed")
NOT_INTERESTED = "not_interested"
_RANK = {name: i for i, name in enumerate(LEVELS)}

_HOSTEL = re.compile(
    r"\b(?:hostels?|hostal|hostle|hostl|hotsel|dorm(?:itory|itories|s)?|accomm?odations?|accomodation|"
    r"chhatravas|chatravas|vasati\s*gruham|"
    r"(?:stay|live|living|staying|residing)\s+(?:on|in|at|inside)\s+(?:the\s+)?campus|campus\s+(?:stay|housing)|"
    r"on[-\s]campus\s+(?:stay|housing|living|room))\b",
    re.IGNORECASE)
# a later message that refers back to the hostel without naming it ("I'll stay there", "book one for me")
_BACK_REF = re.compile(r"\b(?:stay|staying|live|living|room|rooms|there|it|one|that|seat|bed|join)\b", re.IGNORECASE)

_SUBJECT = (r"(?:\bi\b|\bi'?ll\b|\bim\b|\bi'?m\b|\bwe\b|\bwe'?ll\b|\bhe\b|\bshe\b|\bhe'?ll\b|\bshe'?ll\b|"
            r"\bmy\s+(?:son|daughter|child|kid|ward|brother|sister)\b|\bour\s+(?:son|daughter|child|kid)\b|"
            r"\bmain\b|\bmai\b|\bnenu\b|\bmaa\s+(?:abbayi|ammayi)\b|\bmera\s+(?:beta|bachcha)\b|\bmeri\s+beti\b)")
_COMMIT_VERB = (r"(?:plan(?:ning)?|want(?:s|ed)?|wanna|need(?:s)?|will|would\s+like|'d\s+like|'ll|going\s+to|gonna|"
                r"decided|have\s+decided|has\s+decided|am\s+going|prefer|definitely|surely|confirm(?:ed)?|"
                r"would\s+(?:be\s+)?(?:staying|joining|taking)|am\s+(?:staying|joining|taking)|"
                r"is\s+(?:staying|joining|going\s+to)|are\s+(?:staying|joining))")
_ACTION = r"(?:stay|staying|join|joining|take|taking|book|booking|reserve|opt|apply|get|live|living|use|hostel)"
_COMMIT = re.compile(rf"{_SUBJECT}[^.?!]{{0,40}}?\b{_COMMIT_VERB}\b[^.?!]{{0,30}}?\b{_ACTION}\b", re.IGNORECASE)
_COMMIT_FIXED = re.compile(
    r"\badmission\s+(?:along\s+)?with\s+(?:the\s+)?(?:hostel|accomm?odation)"
    r"|\bwith\s+hostel\s+accomm?odation\b"
    r"|\b(?:book|reserve|confirm|block)\s+(?:a\s+|my\s+|one\s+|the\s+)?(?:hostel|room|seat|bed)\b"
    r"|\bhostel\s+(?:booking|reservation|seat\s+for\s+(?:me|my|him|her))\b"
    r"|\bneed\s+(?:a\s+)?hostel\b"
    r"|\bhostel\s+for\s+(?:me|my\s+(?:son|daughter|child|ward))\b"
    r"|\bcount\s+me\s+in\b"
    # Hindi (romanized)
    r"|\bhostel\s+(?:me|mein|main|mai)\s+(?:hi\s+)?(?:rahunga|rahungi|rahenge|rahega|rahegi|rehna\s+hai|rahna\s+hai|"
    r"rahna\s+chahta|rehna\s+chahta|rahna\s+chahti|rehna\s+chahti)"
    r"|\bhostel\s+(?:lena\s+hai|chahiye|lunga|lungi|le\s+lenge|lenge)\b"
    # Telugu (romanized)
    r"|\bhostel\s*(?:lo|lone)\s+(?:untanu|untaanu|untadu|untundi|undali|undalanukuntunna|untam|join\s+avutanu|"
    r"join\s+avtanu|stay\s+chestanu)"
    r"|\bhostel\s+(?:kavali|kaavali|teesukuntanu|tiskuntanu|tisukuntanu)\b",
    re.IGNORECASE)
_NOT_COMMIT = re.compile(r"\b(?:want(?:s)?|wanna|need|would\s+like|'d\s+like)\s+(?:to\s+)?(?:know|ask|check|see|"
                         r"understand|learn|find\s+out|enquire|inquire|information|info|details?)\b", re.IGNORECASE)
_CONSIDER = re.compile(
    r"\b(?:thinking|think(?:ing)?\s+(?:of|about)|consider(?:ing)?|might|may\s+(?:be\s+)?(?:stay|take|join|opt)|maybe|"
    r"probably|possibly|not\s+sure|undecided|don'?t\s+know\s+(?:whether|if)|confused|should\s+(?:i|we|he|she)|is\s+it\s+(?:better|good|safe|worth)|"
    r"which\s+is\s+better|or\s+(?:a\s+)?day\s+scholar|vs\.?\s+day\s+scholar|plan\s+b|later\s+decide|"
    r"soch\s+(?:raha|rahi|rahe)|alochistunna|aalochistunna)\b",
    re.IGNORECASE)
_NEGATION = re.compile(
    r"\b(?:don'?t|do\s+not|dont|doesn'?t|does\s+not|won'?t|will\s+not|wont|not|no\s+need|never|nope|"
    r"no|nahi|nahin|nai|mat|vaddu|vadhu|ledu|avasaram\s+ledu|akkarledu)\b",
    re.IGNORECASE)
_NEGATION_EXEMPT = re.compile(
    r"\b(?:don'?t|do\s+not|dont|not)\s+(?:know|sure|decided|understand|mind|forget)\b|\bno\s+idea\b|"
    r"\bnot\s+yet\s+decided\b|\bis(?:n'?t|\s+not)\s+there\b|\bno\s+problem\b|\bnot\s+only\b|\bnot\s+just\b|"
    r"\bwhy\s+not\b|\bor\s+not\b|\bif\s+not\b",
    re.IGNORECASE)
_DAY_SCHOLAR = re.compile(
    r"\b(?:day[-\s]?scholar|commute|commuting|travel\s+(?:daily|every\s*day)|(?:stay|staying|live|living)\s+"
    r"(?:at|from)\s+(?:my\s+|our\s+)?home|(?:stay|staying)\s+with\s+(?:my\s+)?(?:relatives|family|parents)|"
    r"own\s+(?:flat|house|room)\s+outside|outside\s+(?:the\s+)?campus\s+(?:room|flat|pg))\b",
    re.IGNORECASE)
_QUESTION_START = re.compile(r"^\s*(?:does|do|is|are|can|could|what|which|how|when|where|why|will|would|any|"
                             r"tell\s+me|kya|ela|enti|ekkada)\b", re.IGNORECASE)
_PARENT = re.compile(r"\b(?:my|our)\s+(?:son|daughter|child|kid|ward)\b|\bi\s+am\s+(?:a\s+|his\s+|her\s+)?"
                     r"(?:parent|father|mother|guardian)\b|\b(?:mera\s+beta|meri\s+beti|maa\s+abbayi|maa\s+ammayi)\b",
                     re.IGNORECASE)
_CLAUSE_SPLIT = re.compile(r"[.?!;\n]+|,\s*|\s+\b(?:but|however|though|although|whereas)\b\s+", re.IGNORECASE)


@dataclass
class Assessment:
    level: str = "none"              # none | exploration | consideration | confirmed | not_interested
    on_behalf_of_child: bool = False
    evidence: list[str] = field(default_factory=list)

    @property
    def confirmed(self) -> bool:
        return self.level == "confirmed"


def _clauses(message: str) -> list[tuple[str, bool]]:
    """(clause, is_question) pairs. A clause is a question when it ends with '?' or starts like one."""
    out = []
    pos = 0
    text = message or ""
    for m in list(_CLAUSE_SPLIT.finditer(text)) + [None]:
        end = m.start() if m else len(text)
        piece = text[pos:end].strip()
        sep = m.group(0) if m else ""
        if piece:
            out.append((piece, "?" in sep or bool(_QUESTION_START.match(piece))))
        pos = m.end() if m else len(text)
    return out


def classify_clause(clause: str, is_question: bool, hostel_context: bool) -> str | None:
    """The level one clause expresses, NOT_INTERESTED, or None when it says nothing about the hostel."""
    names_hostel = bool(_HOSTEL.search(clause))
    if _DAY_SCHOLAR.search(clause) and not is_question and not _CONSIDER.search(clause):
        return NOT_INTERESTED
    if not names_hostel and not (hostel_context and _BACK_REF.search(clause)):
        return None
    negated = bool(_NEGATION.search(clause)) and not _NEGATION_EXEMPT.search(clause)
    if negated and not is_question:
        return NOT_INTERESTED
    if _CONSIDER.search(clause):
        return "consideration"
    if _NOT_COMMIT.search(clause):
        return "exploration"
    committed = bool(_COMMIT.search(clause) or _COMMIT_FIXED.search(clause))
    if committed and not is_question:
        return "confirmed"
    if committed and is_question and re.search(r"\b(?:how|where|when)\b.*\b(?:book|reserve|apply|join)\b", clause,
                                               re.IGNORECASE):
        return "consideration"      # "how do I book a hostel room?": a step towards it, not a decision yet
    return "exploration"


def assess(user_messages: list[str]) -> Assessment:
    """Read the student's messages in order (oldest first). The latest clear word wins for a no; otherwise the
    strongest level reached so far stays (asking about fees after deciding does not undo the decision)."""
    result = Assessment()
    recent_hostel = 0          # messages since the hostel was last named (for "I'll stay there")
    for message in user_messages or []:
        if _PARENT.search(message or ""):
            result.on_behalf_of_child = True
        named_here = bool(_HOSTEL.search(message or ""))
        context = named_here or recent_hostel > 0
        for clause, is_q in _clauses(message):
            level = classify_clause(clause, is_q, context)
            if level is None:
                continue
            result.evidence = (result.evidence + [f"{level}: {clause[:80]}"])[-6:]
            if level == NOT_INTERESTED:
                result.level = NOT_INTERESTED
            elif result.level == NOT_INTERESTED:
                if level == "confirmed":           # changed their mind again, explicitly
                    result.level = level
            elif _RANK[level] > _RANK.get(result.level, 0):
                result.level = level
        recent_hostel = 2 if named_here else max(0, recent_hostel - 1)
    return result


def combine(rules: Assessment, model_level: str | None) -> Assessment:
    """Merge the model's reading (note_hostel_interest) with the rules. An explicit no from either wins, except
    that a model 'no' never overrides a decision the rules read in the latest message."""
    if not model_level or model_level == rules.level:
        return rules
    if rules.level == NOT_INTERESTED:
        return rules
    if model_level == NOT_INTERESTED:
        return Assessment(NOT_INTERESTED, rules.on_behalf_of_child, rules.evidence + ["model: not_interested"])
    if model_level in _RANK and _RANK[model_level] > _RANK.get(rules.level, 0):
        return Assessment(model_level, rules.on_behalf_of_child, rules.evidence + [f"model: {model_level}"])
    return rules


def decide(assessment: Assessment, profile: dict, conv_state: dict) -> str | None:
    """What to show after this turn: 'form' (ask for the home state), 'card' (the Home Away From Home card) or
    None. Each is shown once per conversation; 'Maybe later' is never asked again."""
    if not assessment.confirmed:
        return None
    hs = conv_state.get("hostel") or {}
    if profile.get("home_state"):
        return None if hs.get("card_shown_for") == profile.get("home_state") else "card"
    if profile.get("state_form_declined") or hs.get("form_shown"):
        return None
    return "form"
