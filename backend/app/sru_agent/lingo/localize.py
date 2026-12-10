"""Words the CODE wrote (fixed replies, workflow questions, chips) in the student's language (spec section 10).

Most replies are written by the model, already in the right language (instruct.py). Some are written by the
code: workflow steps ("Which programme are you interested in?"), quick facts, confirmations and the suggestion
chips. For a student whose reply language is not English those are put into their language and script by ONE
batched call to the lite model, and:

* every amount, percentage, phone number, e-mail and link must come back exactly (quality.numbers_in), or the
  English original is used;
* results are cached (this server + Redis, 30 days), so the same fixed sentence is never translated twice;
* a chip keeps its English text as its VALUE (what is sent back when it is tapped, which the fixed flows read);
  only the label shown changes. Translated labels never reach the backend as data.
* nothing is translated when the reply language is English, when the model is unavailable, or after a timeout:
  the student then sees the English text, never an empty or invented one.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from collections import OrderedDict
from typing import Awaitable, Callable

from . import registry
from .detect import native_share, script_counts
from .quality import numbers_in, western_digits
from .registry import ENGLISH, LIMITED, ROMAN

log = logging.getLogger("sru_agent")

Translator = Callable[[str], Awaitable[str | None]]   # prompt -> model text

_LOCAL: OrderedDict[str, str] = OrderedDict()
_LOCAL_MAX = 5000
CACHE_SECONDS = 30 * 24 * 3600
TIMEOUT_SECONDS = 6.0
PROMPT_VERSION = "loc-2026-12-10.1"


def _key(text: str, language: str, script: str) -> str:
    h = hashlib.sha256(f"{PROMPT_VERSION}|{language}|{script}|{text}".encode()).hexdigest()[:24]
    return f"sru:loc:{h}"


def wanted(language: str | None, script: str | None) -> bool:
    return bool(language) and language != ENGLISH and registry.script_status(language, script) != LIMITED


def build_prompt(texts: list[str], language: str, script: str) -> str:
    lang = registry.get(language)
    name = lang.name if lang else language
    if script == ROMAN:
        how = (f"natural conversational {name} written in English letters (Roman script), the way students type on "
               f"their phones, never in {registry.script_name(lang.native_script) if lang else 'native script'}")
    else:
        how = f"natural {name} in {registry.script_name(script)}"
    return (
        "You localise short UI texts of SRU Buddy, SR University's admissions assistant, for a student.\n"
        f"Rewrite each item in {how}. Rules:\n"
        "- Keep the meaning exactly; do not add or drop information, greetings or questions.\n"
        "- Keep every number, amount (₹), percentage, date, phone number, e-mail address and URL EXACTLY as given, "
        "with Western digits.\n"
        "- Keep programme and university names (SR University, B.Tech CSE, EAPCET, JEE Main, ...) and common "
        "English academic words students use as they are (admission, scholarship, hostel, fee, placement, "
        "eligibility, semester, campus).\n"
        "- Keep Markdown (**bold**, bullets, line breaks) and emoji as they are.\n"
        "- Return ONLY a JSON array of strings, the same length and order as the input.\n\n"
        f"Input: {json.dumps(texts, ensure_ascii=False)}"
    )


def _valid(original: str, out: str | None, script: str | None = None) -> bool:
    if not isinstance(out, str) or not out.strip():
        return False
    if script == ROMAN and native_share(out) > native_share(original):
        return False                      # "Meeru ఏ program lo...": a Roman reply with native letters in it
    if script and script != ROMAN and re.search(r"[A-Za-z]{3}", original) and not script_counts(out).get(script):
        return False                      # asked for a native script, got none of it
    if numbers_in(original) != numbers_in(out):
        return False
    if original.count("**") != out.count("**"):
        return False
    ratio = len(out) / max(1, len(original))
    return 0.3 <= ratio <= 3.5


def _parse(raw: str | None, n: int) -> list | None:
    if not raw:
        return None
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    try:
        data = json.loads(raw)
    except ValueError:
        m = re.search(r"\[.*\]", raw, re.S)
        if not m:
            return None
        try:
            data = json.loads(m.group(0))
        except ValueError:
            return None
    return data if isinstance(data, list) and len(data) == n else None


async def _cache_get(key: str) -> str | None:
    if key in _LOCAL:
        _LOCAL.move_to_end(key)
        return _LOCAL[key]
    try:
        from .. import memory
        hit = await memory.get_cached_answer(key, CACHE_SECONDS)
        if isinstance(hit, dict) and isinstance(hit.get("t"), str):
            _LOCAL[key] = hit["t"]
            return hit["t"]
    except Exception:
        pass
    return None


async def _cache_put(key: str, value: str) -> None:
    _LOCAL[key] = value
    if len(_LOCAL) > _LOCAL_MAX:
        _LOCAL.popitem(last=False)
    try:
        from .. import memory
        await memory.set_cached_answer(key, {"t": value})
    except Exception:
        pass


async def localize(texts: list[str], language: str | None, script: str | None,
                   translate: Translator | None) -> list[str]:
    """The texts in the student's language and script (each falls back to its original on any doubt)."""
    texts = [t if isinstance(t, str) else str(t) for t in texts]
    if not texts or not wanted(language, script) or translate is None:
        return texts
    out = list(texts)
    misses: list[int] = []
    for i, t in enumerate(texts):
        if not t.strip():
            continue
        hit = await _cache_get(_key(t, language, script))
        if hit is not None:
            out[i] = hit
        else:
            misses.append(i)
    if not misses:
        return out
    batch = [texts[i] for i in misses]
    try:
        raw = await asyncio.wait_for(translate(build_prompt(batch, language, script)), timeout=TIMEOUT_SECONDS)
    except Exception as exc:
        log.info("localisation skipped (%s)", type(exc).__name__)
        return out
    parsed = _parse(raw, len(batch))
    if parsed is None:
        log.info("localisation reply unusable; English kept")
        return out
    for i, translated in zip(misses, parsed):
        translated = western_digits(translated) if isinstance(translated, str) else translated
        if _valid(texts[i], translated, script):
            out[i] = translated.strip()
            await _cache_put(_key(texts[i], language, script), out[i])
    return out


def clear_cache() -> None:
    _LOCAL.clear()
