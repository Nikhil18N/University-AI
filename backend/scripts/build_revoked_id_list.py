"""Build the list of revoked session and conversation IDs (Dec 2026).

Real conversation exports were committed to this public repository in November 2026 and removed on 1 Dec 2026
(commit f9b7c81). The files are gone from the tree but still readable in the git history, and every session or
conversation ID in them works as a key to that student's data through the public API (name, programme, marks).
The API now refuses those IDs (app/revoked_ids.py), so a leaked ID shows nothing.

This script reads every version of those files from the git history, collects the IDs and writes only their
SHA-256 hashes. The IDs themselves are never printed or written, so the list adds nothing to what is already public.

    cd backend && python scripts/build_revoked_id_list.py            # rewrite data/security/revoked_id_hashes.txt
    cd backend && python scripts/build_revoked_id_list.py --check    # exit 1 if the committed list is out of date
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.revoked_ids import HASH_FILE, hash_id  # noqa: E402

# The real-data files removed in f9b7c81 (fix(privacy): remove committed conversation exports).
LEAKED_FILES = (
    "evaluation/all_conversations.jsonl",
    "evaluation/all_conversations_raw.json",
    "evaluation/conversation_analysis.json",
    "evaluation/corrected_examples.jsonl",
    "evaluation/original_conversations.md",
)

UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
# Session/conversation IDs that are not UUIDs, written as a key and value (JSON, JSONL or Markdown notes).
KEYED_ID_RE = re.compile(
    r"""(?:session|conversation)[_ ]?id["']?\s*[:=]\s*["'`]?([A-Za-z0-9_-]{16,64})""", re.IGNORECASE
)

HEADER = """\
# SHA-256 hashes of session and conversation IDs revoked in Dec 2026 (one per line, lower-case hex).
# Built by backend/scripts/build_revoked_id_list.py from the real-data files removed in commit f9b7c81.
# The API refuses these IDs (app/revoked_ids.py). Do not add the IDs themselves to the repository.
"""


def _git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=BACKEND_DIR.parent, capture_output=True, text=True, errors="replace")
    return out.stdout if out.returncode == 0 else ""


def collect_ids() -> tuple[set[str], int]:
    ids: set[str] = set()
    versions = 0
    for path in LEAKED_FILES:
        for commit in _git("log", "--all", "--format=%H", "--", path).split():
            content = _git("show", f"{commit}:{path}")
            if not content:          # the commit that deleted the file
                continue
            versions += 1
            ids.update(UUID_RE.findall(content))
            ids.update(KEYED_ID_RE.findall(content))
    return ids, versions


def render(hashes: set[str]) -> str:
    return HEADER + "".join(f"{h}\n" for h in sorted(hashes))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="fail when the committed list is out of date")
    args = parser.parse_args()

    ids, versions = collect_ids()
    if not versions:
        print("No leaked file versions found in the git history (shallow clone?). Nothing written.")
        return 1 if args.check else 0
    text = render({hash_id(i) for i in ids})
    if args.check:
        current = HASH_FILE.read_text(encoding="utf-8") if HASH_FILE.exists() else ""
        if current != text:
            print(f"{HASH_FILE} is out of date: run scripts/build_revoked_id_list.py")
            return 1
        print(f"{HASH_FILE.name} is up to date ({len(ids)} IDs from {versions} file versions).")
        return 0
    HASH_FILE.parent.mkdir(parents=True, exist_ok=True)
    HASH_FILE.write_text(text, encoding="utf-8")
    print(f"Wrote {len(ids)} hashes from {versions} file versions to {HASH_FILE.relative_to(BACKEND_DIR)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
