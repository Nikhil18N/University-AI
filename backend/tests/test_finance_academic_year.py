"""Finding 5 (Dec 2026 audit): the public finance estimate quoted the 2027-28 fees for any academic year.

Through the real FastAPI route: a supported year is calculated from the policy for that year; an older year and a
future year (2030-31) get insufficient_data that names the year that is published. No database is needed.
"""
from __future__ import annotations

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services import finance_service
from app.schemas.finance import FinanceEstimateRequest


def _post(body: dict) -> tuple[int, dict]:
    async def go():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            res = await client.post("/api/v1/finance/estimate", json=body)
            return res.status_code, res.json()
    return asyncio.run(go())


@pytest.mark.parametrize("year", ["2027-28", "2027-2028", "2027/28", "2027–28"])
def test_supported_year_is_calculated(year):
    code, body = _post({"program": "B.Tech CSE", "academic_year": year, "score_percent": 92})
    assert code == 200, body
    assert body["status"] == "calculated"
    assert body["academic_year"] == "2027-28"
    assert body["scholarship_name"] == "Merit Scholarship (30%)"
    assert float(body["total"]) > 0


@pytest.mark.parametrize("year", ["2025-26", "2026-27", "2030-31"])
def test_unsupported_year_is_not_quoted(year):
    code, body = _post({"program": "B.Tech CSE", "academic_year": year, "score_percent": 92})
    assert code == 200, body
    assert body["status"] == "insufficient_data"
    assert body["total"] is None and body["line_items"] == []
    assert body["available_academic_years"] == ["2027-28"]
    assert any(year in m for m in body["missing_inputs"])
    assert "2027-28" in " ".join(body["assumptions"])


@pytest.mark.parametrize("text", ["2027", "2027-29", "next year", "2027-2029"])
def test_a_year_that_is_not_one_academic_year_is_refused(text):
    code, body = _post({"program": "B.Tech CSE", "academic_year": text})
    assert code == 200 and body["status"] == "insufficient_data"
    assert body["available_academic_years"] == ["2027-28"]


def test_normalise_academic_year():
    assert finance_service.normalise_academic_year("2030-31") == "2030-31"
    assert finance_service.normalise_academic_year("2029-2030") == "2029-30"
    assert finance_service.normalise_academic_year("2027-27") is None


def test_explicit_catalog_names_the_published_years():
    catalog = {"fee_rules": [{"program": "B.Tech CSE", "academic_year": "2026-27", "tuition": 100000,
                              "source": "synthetic-schedule"}], "scholarship_rules": []}
    res = finance_service.estimate_finance(
        FinanceEstimateRequest(program="B.Tech CSE", academic_year="2030-31"), catalog=catalog)
    assert res.status == "insufficient_data" and res.available_academic_years == ["2026-27"]
    same = finance_service.estimate_finance(
        FinanceEstimateRequest(program="B.Tech CSE", academic_year="2026/2027"), catalog=catalog)
    assert same.status == "calculated" and same.total == 100000
