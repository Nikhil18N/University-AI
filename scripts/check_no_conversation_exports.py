#!/usr/bin/env python3
"""Fail if a real conversation export is committed to the repository.

Real chats contain students' messages and session IDs (a session ID is enough to read a student's chat through the
public API). They must stay in git-ignored places such as evaluation/private/. This check runs in the backend tests
(tests/test_no_conversation_exports.py) and in CI, over every tracked file, and flags:

  * the file names the admin export and evaluation/audit_conversations.py produce;
  * JSON / JSONL whose records look like an export: conversations with a session ID and a message list, or
    per-message rows with conversation ID, role and content;
  * the Markdown export ("Student Conversation Training Dataset", "**Session ID:**").

Synthetic fixtures are allowed when every conversation, session and message ID starts with "synthetic-".

Usage:  python scripts/check_no_conversation_exports.py [ROOT]      (exit 1 and a list of files when something is found)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

EXPORT_NAMES = re.compile(
    r"(?:^|/)(?:all_conversations(?:_raw)?\.jsonl?|original_conversations\.md|conversation_analysis\.json|"
    r"corrected_examples\.jsonl|conversations?_export[^/]*|chat_export[^/]*)$", re.IGNORECASE)
MD_MARKERS = ("Student Conversation Training Dataset", "**Session ID:**")
ID_KEYS = ("conversation_id", "session_id", "id", "message_id")
SKIP_DIRS = ("node_modules/", ".git/", "dist/", "evaluation/private/")
MAX_BYTES = 20_000_000


def _tracked_files(root: Path) -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True)
        return [p for p in out.stdout.decode("utf-8", "replace").split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        return [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]


def _synthetic(value) -> bool:
    return isinstance(value, str) and value.startswith("synthetic-")


def _records(text: str, suffix: str) -> list:
    if suffix == ".jsonl":
        rows = []
        for line in text.splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    return []
        return rows
    try:
        data = json.loads(text)
    except ValueError:
        return []
    if isinstance(data, dict):
        data = data.get("conversations", [data])
    return data if isinstance(data, list) else []


def _looks_like_export(records: list) -> tuple[bool, bool]:
    """(looks like an export, every id is synthetic)."""
    found, all_synthetic = False, True
    for r in records:
        if not isinstance(r, dict):
            continue
        conv_like = "session_id" in r and isinstance(r.get("messages"), list)
        msg_like = {"conversation_id", "role", "content"} <= set(r)
        if not (conv_like or msg_like):
            continue
        found = True
        ids = [r.get(k) for k in ID_KEYS if r.get(k)]
        ids += [m.get("id") for m in r.get("messages") or [] if isinstance(m, dict) and m.get("id")]
        if not ids or not all(_synthetic(i) for i in ids):
            all_synthetic = False
    return found, all_synthetic


def problems(root: Path) -> list[str]:
    out = []
    for rel in _tracked_files(root):
        if rel.startswith(SKIP_DIRS) or any(f"/{d}" in f"/{rel}" for d in SKIP_DIRS):
            continue
        path = root / rel
        if not path.is_file():
            continue
        if EXPORT_NAMES.search(rel):
            out.append(f"{rel}: conversation-export file name")
            continue
        suffix = path.suffix.lower()
        if suffix not in (".json", ".jsonl", ".md") or path.stat().st_size > MAX_BYTES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if suffix == ".md":
            if all(m in text for m in MD_MARKERS) or text.count("**Session ID:**") >= 2:
                out.append(f"{rel}: Markdown conversation export")
            continue
        found, synthetic = _looks_like_export(_records(text, suffix))
        if found and not synthetic:
            out.append(f"{rel}: conversation records with real (non 'synthetic-') IDs")
    return out


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parents[1]
    found = problems(root)
    if found:
        print("Conversation exports must not be committed (keep them in evaluation/private/, git-ignored):")
        for f in found:
            print(f"  - {f}")
        return 1
    print("No conversation exports found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
