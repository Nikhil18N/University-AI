"""The library answer (v4.19.3): a showcase card from the official Library Profile 2025-26, and an inviting answer.

Every value on the card must be in the profile (nothing typed in code). A narrow question (timings, plagiarism
software) keeps its own answer. The card is shown once per conversation. A cached answer never hides a newer
answer shape or prompt (the FAQ cache key carries the prompt and answer versions).
"""
from __future__ import annotations

import uuid

import pytest
from google.genai import types

from app.sru_agent import agent, library, memory
from app.sru_agent.prompt import PROMPT_VERSION


def _profile_text() -> str:
    return library._FILE.read_text(encoding="utf-8")


def test_every_card_value_comes_from_the_library_profile():
    card = library.card()
    text = _profile_text().replace("**", "")
    assert card and card["type"] == "library_showcase" and card["source"] == library.SOURCE
    f = library.facts()
    for key in ("sqft", "volumes", "titles", "systems", "members", "reading_seats", "satisfied", "newspapers"):
        assert f[key] in text, key
    for h in card["hours"]:
        assert h["value"].split(" – ")[0].replace(" AM", "").replace(" PM", "") in text
    assert {s["value"] for s in card["stats"]} >= {"53,111", "33,222 sq ft", "10 PM", "84", "8,496", "90%"}
    assert card["eresources"][:3] == ["IEEE Xplore", "J-Gate", "DELNET"]


def test_no_card_when_the_profile_cannot_be_read(monkeypatch):
    library.facts.cache_clear()
    monkeypatch.setattr(library, "_text", lambda: "")
    try:
        assert library.card() is None
        assert library.attach("Tell me about the library", [], "scope-x") is None
    finally:
        library.facts.cache_clear()


@pytest.mark.parametrize("message,overview", [
    ("Tell me about the library", True), ("How is the library at SRU?", True), ("library", True),
    ("Tell me about the SR University library.", True), ("how is librery", True),
    ("library timings?", False), ("Which plagiarism software does the library have?", False),
    ("Are Ph.D. theses in the library?", False), ("hostel rules", False),
])
def test_only_a_general_library_question_gets_the_showcase(message, overview):
    assert library.is_overview(message) is overview


def test_the_card_is_shown_once_per_conversation():
    scope = f"lib-{uuid.uuid4().hex[:8]}:c1"
    first, second = [], []
    assert "inviting sentence" in library.attach("Tell me about the library", first, scope)
    assert [c["type"] for c in first] == ["library_showcase"]
    note = library.attach("How is the library?", second, scope)
    assert second == [] and "already shown" in note


def test_the_answer_cache_key_carries_the_prompt_and_answer_versions():
    key = memory.faq_cache_key("Tell me about the library", {}, {})
    assert PROMPT_VERSION in key and memory.ANSWER_CACHE_VERSION in key


class _Client:
    def __init__(self, text):
        self.text, self.prompts = text, []
        self.aio = self
        self.models = self

    async def generate_content(self, model, contents, config):
        self.prompts.append(config.system_instruction or "")
        self.prompts.extend(p.text for c in contents for p in (getattr(c, "parts", None) or []) if getattr(p, "text", None))
        return types.GenerateContentResponse(candidates=[types.Candidate(
            content=types.Content(role="model", parts=[types.Part.from_text(text=self.text)]))])


@pytest.mark.asyncio
async def test_a_library_question_gets_the_card_and_the_model_gets_the_brief():
    sid, conv = f"lib-{uuid.uuid4().hex[:8]}", f"conv-lib-{uuid.uuid4().hex[:8]}"
    await memory.update_profile(sid, name="Mahesh", phone="9876545712", welcome_actions_shown=True)
    client = _Client("A calm, open-access library you will enjoy studying in.")
    done = [ev async for ev in agent.run_agent("Tell me about the library", sid, conv, client=client, source="typed")][-1]
    assert any(c.get("type") == "library_showcase" for c in done.get("cards") or [])
    assert any("LIBRARY ANSWER" in p for p in client.prompts)
    again = [ev async for ev in agent.run_agent("How is the library at SRU?", sid, conv, client=client,
                                                source="typed")][-1]
    assert not any(c.get("type") == "library_showcase" for c in again.get("cards") or [])
