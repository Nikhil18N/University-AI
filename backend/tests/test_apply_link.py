"""The application link students are given is https://apply.sru.edu.in (Dec 2026: the handbook still pointed some
answers to admission.sru.edu.in). No knowledge file, prompt or app text may send students to the old address."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCANNED = [ROOT / "backend" / "data", ROOT / "backend" / "app", ROOT / "backend" / "prompts", ROOT / "frontend" / "src"]
TEXT = {".md", ".json", ".py", ".ts", ".tsx", ".txt", ".jsonl"}


def test_students_are_sent_to_apply_sru_edu_in():
    old = []
    for base in SCANNED:
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in TEXT and "__pycache__" not in path.parts:
                if "admission.sru.edu.in" in path.read_text(encoding="utf-8", errors="ignore").lower():
                    old.append(str(path.relative_to(ROOT)))
    assert old == [], f"replace admission.sru.edu.in with https://apply.sru.edu.in in: {old}"
    handbook = (ROOT / "backend" / "data" / "handbook" / "11_official_website_facts_nov2026.md").read_text()
    assert "https://apply.sru.edu.in" in handbook
