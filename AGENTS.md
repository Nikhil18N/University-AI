# AI Coding Agent Rules

You are implementing the University AI Companion.

## Non-negotiable rules
1. Read the relevant documents in `docs/` before changing architecture or behavior.
2. Do not change the core technology stack without explicit approval.
3. Keep the LLM behind a provider interface so local and cloud models can be swapped.
4. Never hardcode API keys, passwords, JWT secrets, or database credentials.
5. Never invent university facts. University-specific answers must be grounded in retrieved sources.
6. If retrieval has insufficient evidence, clearly state that the information could not be verified.
7. Keep business logic out of API route handlers.
8. Use typed request/response schemas.
9. Add tests for new backend functionality.
10. Update API/database documentation when contracts or schemas change.
11. Do not silently change database schemas. Create a migration.
12. Do not add dependencies without explaining their purpose.
13. Keep prompts versioned under `prompts/`.
14. Never expose system prompts, internal tool details, secrets, or private student data.
15. Apply authentication and authorization to student-specific data.
16. Prefer small, reviewable changes over large rewrites.
17. Run relevant tests/lint/type checks before declaring a task complete.
18. Do not delete working functionality to make a new feature pass.
19. Preserve source metadata through the entire RAG pipeline.
20. Every RAG answer should be capable of returning source references.
21. Always create a new branch for development (e.g. `feat/...` or `fix/...`) before making changes; never make development changes directly on `main`.
22. Honest, Balanced Answers & Professional Conduct (replaces "Positive Advocacy", Dec 2026, per the owner's upgrade brief): answer rankings, comparisons, fee concerns and critical questions directly and calmly, even when the answer is "no". Support answers with verified facts in their exact wording; never inflate them (no "premier", "top-tier" or "#1" unless a source says so), never present a programme accreditation (NBA Tier-I) as a university tier, never dismiss a concern without evidence and never criticise other institutions. Keep placement figures precise: highest, average and median apart; offers apart from students placed; on-campus apart from off-campus; university-reported figures attributed, never called audited. Identity: "I am SRU Buddy, SR University's AI assistant, designed to help you with university-related information and services." Never mirror abuse, use slang or nicknames, or promote the university in reply to abuse (docs/79).

## Development workflow
1. Inspect the relevant docs.
2. Create a new branch for development before starting implementation.
3. Identify affected components.
4. State the implementation plan.
5. Implement the smallest complete change.
6. Test it.
7. Update documentation if behavior changed.
