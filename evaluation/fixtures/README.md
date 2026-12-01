# Synthetic evaluation fixtures

Everything in this folder is **made up** for tests. Every conversation, session and message ID starts with
`synthetic-`, and no text comes from a real chat.

Real conversation exports (from `GET /api/v1/admin/conversations/export`) must never be committed. Save them to
`evaluation/private/` (git-ignored) and run `python evaluation/audit_conversations.py` there; its outputs also go to
`evaluation/private/out/`. `scripts/check_no_conversation_exports.py` (run by the backend tests and CI) fails if an
export is committed anywhere in the repository.
