"""Finding 8 (Dec 2026 audit): incorrect or missing citations.

A passage was cited whenever it shared three words with the answer: a passage saying the library CLOSES on Sunday
evenings was cited for an answer saying it OPENS; a different amount or date kept the citation; a Telugu answer lost
every citation. Now passage ids travel with the answer (also in Telugu) and a passage is cited only when it supports
the sentence; with no support the answer says it could not be verified. Synthetic passages and a fake model.
"""
from __future__ import annotations

import asyncio

import pytest
from google.genai import types

from app.sru_agent import agent, citations, memory, response_builder

LIB_TITLE = "Synthetic Library Rules"
LIB = ("The central library is open from 8 AM to 9 PM on weekdays. "
       "On Sunday evenings the library closes at 6 PM.")
FEE_TITLE = "Synthetic Hostel Notice"
FEE = "The hostel fee for a Non-AC 4-sharing room is ₹1,15,000 per year. Hostel applications close on 30 June 2027."
LIB_ID = citations.passage_id(LIB_TITLE, LIB)
FEE_ID = citations.passage_id(FEE_TITLE, FEE)
PASSAGES = (f"[{LIB_TITLE} | source: synthetic-handbook | id: {LIB_ID}]\n{LIB}\n\n"
            f"[{FEE_TITLE} | source: synthetic-handbook | id: {FEE_ID}]\n{FEE}")


@pytest.mark.parametrize("claim,ok", [
    ("The library opens on Sunday evenings.", False),                       # negation / opposite
    ("The library does not close on Sunday evenings.", False),
    ("The library is open until 9 PM on Sunday evenings.", False),          # weekday time put on Sunday
    ("On Sundays the library closes at 7 PM.", False),                      # wrong time
    ("The library closes at 6 PM on Sunday evenings.", True),
    ("The library is open from 8 AM to 9 PM on weekdays.", True),
    ("లైబ్రరీ ఆదివారం సాయంత్రం 6 గంటలకు మూసివేయబడుతుంది.", True),             # faithful Telugu
    ("లైబ్రరీ ఆదివారం సాయంత్రం తెరిచి ఉంటుంది.", False),                      # Telugu: "it is open"
])
def test_library_support(claim, ok):
    assert citations.supports(claim, LIB)[0] is ok


@pytest.mark.parametrize("claim,ok", [
    ("The Non-AC 4-sharing hostel fee is ₹1,15,000 per year.", True),
    ("The Non-AC 4-sharing hostel fee is ₹1,25,000 per year.", False),       # amount
    ("Hostel applications close on 30 July 2027.", False),                  # date
    ("Hostel applications close on 30 June 2027.", True),
])
def test_amount_and_date_support(claim, ok):
    assert citations.supports(claim, FEE)[0] is ok


def _sel(answer):
    return response_builder.answer_citations(answer, [], PASSAGES)


def test_contradicted_claim_is_not_cited_even_when_the_model_names_the_passage():
    sel = _sel(f"Yes, the library opens on Sunday evenings [{LIB_ID}].")
    assert sel["sources"] == [] and sel["rejected"] and sel["had_passages"]
    assert "[P" not in sel["answer"]


def test_supported_claims_keep_their_own_sources():
    sel = _sel(f"The library closes at 6 PM on Sunday evenings [{LIB_ID}]. "
               f"A Non-AC 4-sharing room is ₹1,15,000 per year [{FEE_ID}].")
    assert [s["title"] for s in sel["sources"]] == [LIB_TITLE, FEE_TITLE]


def test_a_faithful_telugu_answer_keeps_the_citation():
    sel = _sel(f"లైబ్రరీ ఆదివారం సాయంత్రం 6 గంటలకు మూసివేయబడుతుంది [{LIB_ID}].")
    assert [s["title"] for s in sel["sources"]] == [LIB_TITLE]
    assert sel["answer"].endswith("మూసివేయబడుతుంది.") or "[P" not in sel["answer"]


def test_an_answer_without_ids_is_still_checked():
    assert _sel("The library opens on Sunday evenings.")["sources"] == []
    assert [s["title"] for s in _sel("On Sunday evenings the library closes at 6 PM.")["sources"]] == [LIB_TITLE]


def test_ids_are_never_shown_while_streaming():
    text = f"The library closes at 6 PM on Sunday evenings [{LIB_ID}"
    cut = citations.safe_stream_cut(text, len(text))
    assert "[" not in text[:cut]
    assert citations.strip_markers(f"Open [{LIB_ID}] daily [{LIB_ID}, {FEE_ID}].") == "Open daily."


# ---- through the agent: generation -> final answer -> done event --------------------------------------------------
class FakeModel:
    def __init__(self, reply):
        self.reply = reply
        self.aio = self
        self.models = self
        self.prompts = []

    async def generate_content(self, model, contents, config):
        self.prompts.append(str(config.system_instruction))
        return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(
            role="model", parts=[types.Part.from_text(text=self.reply)]))])


def _run(monkeypatch, reply, message="Can I sit and study there on a Sunday evening?"):
    fake = FakeModel(reply)
    monkeypatch.setattr(agent, "get_client", lambda *a, **k: fake)
    monkeypatch.setattr(agent.config, "GEMINI_API_KEYS", [], raising=False)
    monkeypatch.setattr(agent._ring, "next_key", lambda: None)

    async def passages(_query):
        return PASSAGES
    monkeypatch.setattr(agent, "_hybrid_handbook_context", passages)

    async def go():
        sid = f"cite-{asyncio.get_running_loop().time():.0f}-{id(fake)}"
        await memory.update_profile(sid, name="Test Student", phone="9876543210", welcome_actions_shown=True)
        return [ev async for ev in agent.run_agent(message, sid, None)], fake
    return asyncio.run(go())


def test_agent_does_not_cite_a_passage_that_contradicts_the_answer(monkeypatch):
    events, fake = _run(monkeypatch, f"Yes, the library opens on Sunday evenings [{LIB_ID}].")
    done = events[-1]
    assert done["type"] == "done", done
    assert any(LIB_ID in p for p in fake.prompts)                       # the model was given the passage id
    assert done["sources"] == []
    assert citations.INSUFFICIENT_NOTE in done["answer"]                 # says it could not be verified
    shown = "".join(e.get("delta", "") for e in events if e["type"] == "token")
    assert "[P" not in done["answer"] and "[P" not in shown


def test_agent_cites_the_supporting_passage_in_english_and_telugu(monkeypatch):
    for reply in (f"The library closes at 6 PM on Sunday evenings [{LIB_ID}].",
                  f"లైబ్రరీ ఆదివారం సాయంత్రం 6 గంటలకు మూసివేయబడుతుంది [{LIB_ID}]."):
        events, _ = _run(monkeypatch, reply)
        done = events[-1]
        assert done["type"] == "done", done
        assert [s["title"] for s in done["sources"]] == [LIB_TITLE], (reply, done["sources"])
        assert citations.INSUFFICIENT_NOTE not in done["answer"] and "[P" not in done["answer"]
