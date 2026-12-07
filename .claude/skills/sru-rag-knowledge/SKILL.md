---
name: sru-rag-knowledge
description: Adding or changing SRU handbook knowledge, the BM25 + Chroma hybrid index, source metadata and re-indexing. Use when editing backend/data/handbook/, ingestion scripts or retrieval code.
---

# SRU knowledge base and retrieval

- Approved knowledge lives in `backend/data/handbook/NN_*.md`. Every file must be registered in
  `backend/scripts/ingest_handbook_docs.py` (`HANDBOOK_DOCS`: file, title, department, effective_date) so it gets source
  metadata in both indexes.
- Retrieval (`services/agent_knowledge_service.agent_knowledge_search`): BM25 keyword index over the handbook plus
  Chroma vectors (`gemini-embedding-001`), cosine distance cut 0.42, reciprocal rank fusion, top 6. Source metadata
  must survive to the answer (AGENTS.md rules 19-20).
- Never invent university facts. If retrieval is thin, the answer says the information could not be verified.
- Never put credentials, login names, private IP addresses or personal e-mails in the handbook: anything there can be
  quoted to any visitor. `tests/test_v4181_library_profile.py` scans every handbook file.
- Conflicting sources: keep both, name both with their dates, and flag to the university. Example still open: Ph.D.
  plagiarism software (regulations: Turnitin/iThenticate; Library Profile 2025-26: Drill Bit Extreme via INFLIBNET
  ShodhShuddhi). Available library software is not the same as the mandatory thesis check; until the Dean, R&D
  confirms, state the uncertainty.

Re-index after a handbook change (needs PostgreSQL and a Gemini key; docs/71-handbook-index-dec-2026.md):
1. `python scripts/rebuild_handbook_index.py` (from backend/) re-embeds only files whose current version is not in the
   index, applies the start-up fee clean-up and checks the result. `tests/test_handbook_index_current.py` fails in CI
   until this is done, so production never re-embeds at start-up (its disk is ephemeral).
2. Check vectors with `python scripts/repair_vector_index.py`; `--rebuild-to DIR` writes a clean copy.
3. Commit only `backend/chroma_data/chroma.sqlite3` and `handbook.sha256`. Discard runtime churn after tests:
   `git checkout -- backend/chroma_data` (after committing a rebuilt index, not before: it restores the committed one).
