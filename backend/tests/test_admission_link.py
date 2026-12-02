"""The application link students are given is https://admission.sru.edu.in/ (Dec 2026). No knowledge file, prompt,
fixed reply, card or widget default may send them to apply.sru.edu.in. (The CORS allow-list may still name other
SRU sites that embed the widget; those are origins, not links shown to students.)"""
from __future__ import annotations

from pathlib import Path

from app.sru_agent import config

ROOT = Path(__file__).resolve().parents[2]
SCANNED = [ROOT / "backend" / "data", ROOT / "backend" / "app", ROOT / "backend" / "prompts",
           ROOT / "backend" / "scripts", ROOT / "frontend" / "src"]
TEXT = {".md", ".json", ".py", ".ts", ".tsx", ".txt", ".jsonl"}


def test_students_are_sent_to_admission_sru_edu_in():
    old = []
    for base in SCANNED:
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in TEXT and "__pycache__" not in path.parts:
                if "apply.sru.edu.in" in path.read_text(encoding="utf-8", errors="ignore").lower():
                    old.append(str(path.relative_to(ROOT)))
    assert old == [], f"use https://admission.sru.edu.in/ instead of apply.sru.edu.in in: {old}"
    assert config.APPLY_URL == "https://admission.sru.edu.in/"


def test_the_handbook_and_fee_card_give_the_admission_portal():
    hb = (ROOT / "backend" / "data" / "handbook" / "08_admissions_fees_scholarships_and_eligibility.md").read_text()
    assert "https://admission.sru.edu.in/" in hb
    from app.services import card_service
    assert card_service.APPLICATION_AD_CARD["cta_url"] == "https://admission.sru.edu.in/"
