"""A PG applicant's degree percentage is never saved as the 12th-class "percent" (Rose, 30 Nov 2026).

Rose chose MCA and typed "I scored 78% in my degree". The guided check synced its "percent" into the profile, so
78% also became her 12th marks (and a later B.Tech fee would have used it). The MCA tuition shown was also the
M.Tech figure (₹1,00,000) instead of MCA's ₹1,50,000.
"""
import asyncio
import uuid

from app.sru_agent import fee_coordinator, fees, memory


def _sid():
    return f"pgm-{uuid.uuid4().hex[:16]}"


async def _noop(**_):
    return None


def test_pg_guided_check_saves_degree_percent_not_12th_percent():
    sid = _sid()
    ctx = {"session_id": sid}
    asyncio.run(fee_coordinator.sync_intake_updates(
        {"program": "mca", "percent": 78.0, "waiting_for": "done"}, sid, {}, ctx, _noop))
    prof = asyncio.run(memory.get_profile(sid))
    assert prof.get("degree_percent") == 78.0
    assert prof.get("percent") in (None, "")
    assert prof.get("program_interest") == "mca"


def test_ug_guided_check_still_saves_12th_percent():
    sid = _sid()
    ctx = {"session_id": sid}
    asyncio.run(fee_coordinator.sync_intake_updates(
        {"program": "btech_cse", "percent": 88.0, "board": "state_board"}, sid, {}, ctx, _noop))
    prof = asyncio.run(memory.get_profile(sid))
    assert prof.get("percent") == 88.0 and prof.get("degree_percent") in (None, "")


def test_mca_tuition_is_its_own_not_mtech():
    assert fees.calculate_fee("mca")["program_key"] == "mca"
    assert fees.load_data()["programs"]["mca"]["tuition_per_year"] != fees.load_data()["programs"]["mtech"]["tuition_per_year"]
