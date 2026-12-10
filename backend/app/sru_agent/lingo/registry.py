"""The language registry (registry.json) and the measured support status of each language (quality.json).

Codes are BCP 47 language tags ("te", "hi", "kok", "sat"); scripts are ISO 15924 codes ("Latn", "Telu", "Deva").
A language is only called "supported" when the multilingual evaluation (evals/language/run_language_eval.py)
measured it above the thresholds in quality.json; until then it is "beta" or "limited". Nothing here is a guess
about a student: the registry describes languages, not people.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

_DIR = Path(__file__).resolve().parent
ENGLISH = "en"
ROMAN = "Latn"

SUPPORTED, BETA, LIMITED = "supported", "beta", "limited"


@dataclass(frozen=True)
class Language:
    code: str
    name: str
    native: str
    group: str
    popular: int
    scripts: tuple[str, ...]
    aliases: tuple[str, ...] = field(default_factory=tuple)

    @property
    def native_script(self) -> str:
        return self.scripts[0]

    @property
    def is_english(self) -> bool:
        return self.code == ENGLISH

    def script_ok(self, script: str | None) -> bool:
        return script == ROMAN or script in self.scripts


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads((_DIR / "registry.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _quality() -> dict:
    path = _DIR / "quality.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {}


def version() -> str:
    return _data()["version"]


@lru_cache(maxsize=1)
def all_languages() -> tuple[Language, ...]:
    return tuple(Language(code=d["code"], name=d["name"], native=d["native"], group=d["group"],
                          popular=int(d.get("popular", 99)), scripts=tuple(d["scripts"]),
                          aliases=tuple(d.get("aliases") or ())) for d in _data()["languages"])


@lru_cache(maxsize=1)
def _by_code() -> dict[str, Language]:
    return {lang.code: lang for lang in all_languages()}


def get(code: str | None) -> Language | None:
    if not code:
        return None
    return _by_code().get(str(code).strip().lower().split("-")[0]) or _by_code().get(str(code).strip())


def scripts() -> dict:
    return dict(_data()["scripts"])


def script_name(code: str | None) -> str:
    return (scripts().get(code or "") or {}).get("name") or (code or "")


def is_known_script(code: str | None) -> bool:
    return bool(code) and code in scripts()


@lru_cache(maxsize=1)
def _name_index() -> dict[str, str]:
    idx: dict[str, str] = {}
    for lang in all_languages():
        for n in (lang.name, lang.native, lang.code, *lang.aliases):
            idx[_key(n)] = lang.code
        # "Manipuri (Meitei)" -> "manipuri"
        idx[_key(re.sub(r"\s*\(.*\)", "", lang.name))] = lang.code
    return idx


def _key(text: str) -> str:
    return re.sub(r"[\s_\-.]+", " ", (text or "").strip().lower())


def find_by_name(text: str | None) -> Language | None:
    """'Telugu', 'telugu', 'తెలుగు', 'Marwari' -> the language (or None)."""
    code = _name_index().get(_key(text or ""))
    return get(code) if code else None


def name_patterns() -> list[tuple[str, str]]:
    """(lower-case name, code) for every way a language is written, longest first (for message parsing)."""
    pairs = sorted(_name_index().items(), key=lambda kv: -len(kv[0]))
    return [(name, code) for name, code in pairs if len(name) >= 3 or not name.isascii()]


# ---- measured support -----------------------------------------------------------------------------------------
def status(code: str | None) -> str:
    """supported / beta / limited, from the measured evaluation. English is always supported. A language the
    evaluation has not measured yet is 'beta' when it is a scheduled language and 'limited' otherwise."""
    lang = get(code)
    if lang is None:
        return LIMITED
    if lang.is_english:
        return SUPPORTED
    measured = (_quality().get("languages") or {}).get(lang.code) or {}
    if measured.get("status") in (SUPPORTED, BETA, LIMITED):
        return measured["status"]
    return BETA if lang.group == "scheduled" else LIMITED


def script_status(code: str | None, script: str | None) -> str:
    """Support for writing replies in this script (e.g. Santali in Ol Chiki may be limited while Roman is beta)."""
    lang = get(code)
    if lang is None:
        return LIMITED
    if lang.is_english or script == ROMAN:
        return status(code)
    measured = (((_quality().get("languages") or {}).get(lang.code) or {}).get("scripts") or {}).get(script or "")
    if measured in (SUPPORTED, BETA, LIMITED):
        return measured
    return status(code)


def public_registry() -> dict:
    """What the frontend and the admin dashboard need: names, scripts and the measured status."""
    return {
        "version": version(),
        "scripts": scripts(),
        "languages": [
            {"code": lang.code, "name": lang.name, "native": lang.native, "group": lang.group,
             "popular": lang.popular, "scripts": list(lang.scripts), "status": status(lang.code),
             "script_status": {s: script_status(lang.code, s) for s in (ROMAN, *lang.scripts)}}
            for lang in sorted(all_languages(), key=lambda lg: (lg.popular, lg.name))
        ],
        "quality_measured_at": _quality().get("measured_at"),
    }
