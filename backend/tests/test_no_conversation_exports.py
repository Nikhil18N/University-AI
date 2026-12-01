"""Finding 1 (Dec 2026 audit): real conversation exports were committed to the public repository.

The exports are gone; these tests keep them from coming back and keep the evaluation pipeline working on synthetic
data only.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check = _load("check_no_conversation_exports", ROOT / "scripts" / "check_no_conversation_exports.py")
audit = _load("audit_conversations", ROOT / "evaluation" / "audit_conversations.py")
FIXTURE = ROOT / "evaluation" / "fixtures" / "synthetic_conversations_raw.json"


def test_repository_has_no_conversation_exports():
    assert check.problems(ROOT) == []


def test_the_audited_export_files_are_gone():
    for name in ("all_conversations_raw.json", "all_conversations.jsonl", "original_conversations.md",
                 "conversation_analysis.json", "corrected_examples.jsonl"):
        assert not (ROOT / "evaluation" / name).exists(), name


def _git_repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _add(repo: Path, rel: str, text: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", rel], check=True)


def test_the_check_catches_renamed_and_markdown_exports(tmp_path):
    repo = _git_repo(tmp_path)
    real_like = [{"conversation_id": "a1b2c3d4-0000-4000-8000-000000000001", "session_id": "s-123",
                  "messages": [{"id": "m-1", "role": "user", "content": "hello"}]}]
    _add(repo, "data/backup.json", json.dumps(real_like))
    _add(repo, "notes/chats.jsonl", json.dumps({"conversation_id": "c-9", "role": "user", "content": "x"}) + "\n")
    _add(repo, "docs/export.md", "# University AI Companion — Student Conversation Training Dataset\n"
                                 "- **Session ID:** `abc`\n")
    _add(repo, "evaluation/all_conversations_raw.json", "[]")
    found = "\n".join(check.problems(repo))
    for rel in ("data/backup.json", "notes/chats.jsonl", "docs/export.md", "evaluation/all_conversations_raw.json"):
        assert rel in found, rel


def test_synthetic_fixtures_and_private_folder_are_allowed(tmp_path):
    repo = _git_repo(tmp_path)
    _add(repo, "evaluation/fixtures/synthetic.json", FIXTURE.read_text(encoding="utf-8"))
    _add(repo, "evaluation/questions.json", json.dumps([{"input": "Is there a hostel?", "expected": "yes"}]))
    (repo / "evaluation" / "private").mkdir(parents=True)
    (repo / "evaluation" / "private" / "all_conversations_raw.json").write_text("[]")   # untracked: ignored
    assert check.problems(repo) == []


def test_every_fixture_id_is_synthetic():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    for conv in data:
        assert conv["conversation_id"].startswith("synthetic-") and conv["session_id"].startswith("synthetic-")
        assert all(m["id"].startswith("synthetic-") for m in conv["messages"])


def test_audit_pipeline_runs_on_the_synthetic_fixture(tmp_path):
    out = tmp_path / "out"
    assert audit.main(["--input", str(FIXTURE), "--out-dir", str(out)]) == 0
    analysis = json.loads((out / "conversation_analysis.json").read_text())
    assert analysis["summary"]["total_conversations"] == 4 and analysis["summary"]["total_messages"] == 6
    assert analysis["quality_flags"]["empty_or_very_short_responses"]["count"] == 1
    assert analysis["quality_flags"]["suspected_hallucinations"]["count"] == 1
    assert len((out / "all_conversations.jsonl").read_text().strip().splitlines()) == 6
    assert len((out / "thumbs_up_pairs.jsonl").read_text().strip().splitlines()) == 1
    # the curated benchmark is never written by the export script
    assert not (out / "evaluation_dataset.jsonl").exists()


def test_default_paths_are_git_ignored():
    assert audit.DEFAULT_INPUT.parent.name == "private" and audit.DEFAULT_OUT_DIR.parent.name == "private"
    res = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "evaluation/private/x.json"])
    assert res.returncode == 0
