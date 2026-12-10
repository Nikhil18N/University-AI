"""The language of one chat turn: resolved once, saved, and shared by everything that turn writes (docs/75).

run_agent() calls begin() before anything else. It resolves the reply language and script (lingo.resolve), saves
what the student explicitly changed ("from now on Hindi" -> the profile; "explain in English" -> this
conversation), records the detection, and keeps the result in a context variable so the prompt, the fixed
replies, the chips, the Home Away From Home card and the telemetry all use the SAME language.
"""
from __future__ import annotations

import contextvars
import logging
from datetime import datetime, timezone

from . import memory
from .lingo import registry
from .lingo.resolve import PROFILE_KEYS, Resolution, preferences_public, resolve

log = logging.getLogger("sru_agent")

_CURRENT: contextvars.ContextVar[Resolution | None] = contextvars.ContextVar("sru_turn_language", default=None)

_event_recorder = None   # async (session_id, before: dict, after: dict, source: str) -> None  (app/services)
_lead_syncer = None      # async (profile: dict) -> int


def set_event_recorder(fn):
    global _event_recorder
    _event_recorder = fn


def set_lead_syncer(fn):
    global _lead_syncer
    _lead_syncer = fn


def current() -> Resolution | None:
    return _CURRENT.get()


def set_current(res: Resolution | None):
    return _CURRENT.set(res)


def for_message(message: str, profile: dict | None, conv_state: dict | None, source: str | None = "typed"
                ) -> Resolution:
    """The turn's resolution when begin() ran (the normal path), else a fresh one (internal callers, tests)."""
    res = _CURRENT.get()
    if res is not None:
        return res
    return resolve(message, profile, conv_state, source or "typed")


async def begin(message: str, session_id: str, conversation_id, source: str | None = "typed") -> Resolution:
    profile = await memory.get_profile(session_id)
    conv_state = await memory.get_conversation_state(session_id, conversation_id)
    res = resolve(message, profile, conv_state, source or "typed")
    _CURRENT.set(res)
    try:
        await _save(res, session_id, conversation_id, profile, conv_state, source="chat")
    except Exception:
        log.exception("language state not saved")
    return res


async def _save(res: Resolution, session_id, conversation_id, profile: dict, conv_state: dict, source: str):
    state_changes = {k: v for k, v in res.state_updates.items() if conv_state.get(k) != v}
    if state_changes:
        await memory.update_conversation_state(session_id, conversation_id, **state_changes)
    changes = {k: v for k, v in res.profile_updates.items() if profile.get(k) != v}
    if not changes:
        return
    explicit = "preferred_language" in changes or "preferred_script" in changes
    if not explicit and set(changes) == {"language_preference_updated_at"}:
        return
    before = preferences_public(profile)
    new_profile = await memory.update_profile(session_id, **changes)
    if explicit:
        await _after_preference_change(session_id, before, new_profile, source)


async def _after_preference_change(session_id: str, before: dict, profile: dict, source: str) -> None:
    after = preferences_public(profile)
    if _event_recorder is not None:
        try:
            await _event_recorder(session_id, before, after, source)
        except Exception as exc:
            log.warning("language preference event not recorded: %s", type(exc).__name__)
    await sync_lead(profile)


async def sync_lead(profile: dict) -> None:
    if _lead_syncer is None or not (profile.get("phone") or profile.get("last_lead_id")):
        return
    try:
        await _lead_syncer(dict(profile))
    except Exception as exc:
        log.warning("language lead sync skipped: %s", type(exc).__name__)


# ---- settings (the language form and the in-chat settings) ------------------------------------------------------
class PreferenceError(ValueError):
    pass


async def update_preferences(session_id: str, *, conversation_id=None, preferred_language=..., preferred_script=...,
                             auto_language_switch=..., onboarding=None, source: str = "settings",
                             custom_language: str | None = None) -> dict:
    """Save the student's language settings. `...` = leave as it is; preferred_language=None = auto-detect.
    Changing the settings never touches the chat history, the fee / scholarship / admission details or any
    workflow; it only clears this conversation's temporary language switch so the new choice applies at once."""
    profile = await memory.get_profile(session_id)
    before = preferences_public(profile)
    changes: dict = {}
    remove: list[str] = []
    if preferred_language is not ...:
        if preferred_language in (None, "", "auto"):
            remove.append("preferred_language")
        else:
            lang = registry.get(preferred_language) or registry.find_by_name(preferred_language)
            if lang is None:
                raise PreferenceError("Unknown language.")
            changes["preferred_language"] = lang.code
    if custom_language is not None:
        label = " ".join(str(custom_language).split())[:60]
        if label:
            known = registry.find_by_name(label)
            if known is not None:
                changes["preferred_language"] = known.code
            else:
                changes["preferred_language_other"] = label   # kept for staff; replies follow the fallback rules
        else:
            remove.append("preferred_language_other")
    if preferred_script is not ...:
        if preferred_script in (None, "", "default"):
            remove.append("preferred_script")
        elif not registry.is_known_script(preferred_script):
            raise PreferenceError("Unknown script.")
        else:
            code = changes.get("preferred_language") or profile.get("preferred_language")
            lang = registry.get(code)
            if lang is not None and not lang.script_ok(preferred_script):
                raise PreferenceError("That script is not used for this language.")
            changes["preferred_script"] = preferred_script
    if auto_language_switch is not ...:
        changes["auto_language_switch"] = bool(auto_language_switch)
    if onboarding in ("completed", "skipped"):
        changes["language_onboarding"] = onboarding
    explicit = any(k in changes for k in ("preferred_language", "preferred_script", "auto_language_switch")) or \
        any(k in remove for k in ("preferred_language", "preferred_script"))
    if explicit:
        changes["language_preference_updated_at"] = datetime.now(timezone.utc).isoformat()
    new_profile = dict(profile)
    new_profile.update(changes)
    for key in remove:
        new_profile.pop(key, None)
    if new_profile != profile:
        await memory.replace_profile(session_id, new_profile)
    if conversation_id and explicit:
        try:
            await memory.update_conversation_state(session_id, conversation_id, language_override=None)
        except Exception:
            log.exception("conversation language override not cleared")
    if explicit:
        await _after_preference_change(session_id, before, new_profile, source)
    return public(new_profile)


def public(profile: dict | None) -> dict:
    out = preferences_public(profile)
    out["preferred_language_other"] = (profile or {}).get("preferred_language_other")
    return out


DURABLE_KEYS = PROFILE_KEYS + ("preferred_language_other",)
