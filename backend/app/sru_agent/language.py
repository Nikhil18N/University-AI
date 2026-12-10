"""Reply language helpers kept for older callers. The engine is app/sru_agent/lingo (docs/75).

Before Dec 2026 (v2) this module decided the reply language from the latest message alone, with five fixed
values. It now delegates to the Adaptive Language Intelligence engine: the student's saved language and script,
explicit requests ("Explain in English", "Telugu script lo cheppu"), detection with confidence for 23+ languages,
and the conversation's active language. The old names below still work and map onto the engine.

Behaviour change (spec section 7): a short message without a language of its own ("ok", "yes", "hlo") now keeps
the conversation's language instead of switching to English.
"""
from __future__ import annotations

from .lingo import detect as _detect, instruct as _instruct, registry as _registry
from .lingo.resolve import Resolution

ENGLISH, TELUGU, HINGLISH, HINDI, TAMIL = "english", "telugu_roman", "hinglish", "hindi", "tamil"
_LEGACY_TO_CODE = {ENGLISH: ("en", "Latn"), TELUGU: ("te", "Latn"), HINGLISH: ("hi", "Latn"),
                   HINDI: ("hi", "Deva"), TAMIL: ("ta", "Taml")}


def _legacy(code: str | None, script: str | None) -> str | None:
    if code is None:
        return None
    if code == "en":
        return ENGLISH
    if code == "te":
        return TELUGU
    if code == "hi":
        return HINDI if script == "Deva" else HINGLISH
    if code == "ta" and script == "Taml":
        return TAMIL
    return code


def detect(message: str) -> str | None:
    """The language of this message (old values), or None when it has none of its own ("ok", "92%", "yes").
    Native Telugu script maps to TELUGU (Roman Telugu replies are the default)."""
    det = _detect.detect(message)
    if det.language is None:
        return None
    if det.language == "te":
        return TELUGU
    return _legacy(det.language, det.script)


def reply_language(message: str, previous: str | None = None) -> str:
    det = _detect.detect(message)
    if det.language is None or not det.confident and previous:
        return previous or (detect(message) or ENGLISH)
    return detect(message) or previous or ENGLISH


def _as_resolution(lang) -> Resolution:
    if isinstance(lang, Resolution):
        return lang
    code, script = _LEGACY_TO_CODE.get(lang or ENGLISH, (lang or "en", "Latn"))
    if not _registry.get(code):
        code, script = "en", "Latn"
    return Resolution(language=code, script=script, source="legacy",
                      detection=_detect.Detection(code, script, 1.0))


def instruction(lang) -> str:
    """One line for the prompt: the reply language for THIS message (a Resolution, or an old value)."""
    return _instruct.instruction(_as_resolution(lang))


_NOT_VERIFIED = {
    ("en", "Latn"): ("I couldn't verify this in SR University's official sources, so please confirm it with the "
                     "Admissions Office (833 100 3030)."),
    ("te", "Latn"): ("Idi SR University official sources lo verify cheyyalekapoyanu, kabatti Admissions Office "
                     "(833 100 3030) tho okasari confirm cheskondi."),
    ("hi", "Latn"): ("Yeh main SR University ke official sources mein verify nahi kar paaya, isliye Admissions Office "
                     "(833 100 3030) se confirm kar lijiye."),
    ("hi", "Deva"): ("मैं इसे SR University के आधिकारिक स्रोतों में सत्यापित नहीं कर पाया, कृपया Admissions Office "
                     "(833 100 3030) से पुष्टि करें।"),
    ("mr", "Latn"): ("He mi SR University chya official sources madhe verify karu shakalo nahi, tyamule Admissions "
                     "Office (833 100 3030) kade ekda confirm kara."),
    ("ta", "Latn"): ("Idhai SR University official sources-la verify panna mudiyala, adhanaala Admissions Office "
                     "(833 100 3030)-la oru thadavai confirm pannikonga."),
    ("kn", "Latn"): ("Idannu SR University official sources-alli verify maadalu aagalilla, dayavittu Admissions "
                     "Office (833 100 3030) jothe confirm maadi."),
    ("ml", "Latn"): ("Ithu SR University official sources-il verify cheyyan kazhinjilla, athukondu Admissions Office "
                     "(833 100 3030)-il onnu confirm cheyyoo."),
    ("bn", "Latn"): ("Eta ami SR University-r official sources-e verify korte parini, tai Admissions Office "
                     "(833 100 3030)-e ekbar confirm kore nin."),
}


def not_verified_note(lang) -> str:
    res = _as_resolution(lang)
    return _NOT_VERIFIED.get((res.language, res.script)) or _NOT_VERIFIED[("en", "Latn")]


ALL_NOT_VERIFIED_NOTES = tuple(_NOT_VERIFIED.values())
