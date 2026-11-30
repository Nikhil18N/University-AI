---
name: sru-performance-telemetry
description: Latency, token, cache and cost measurement for SRU Buddy using turn_telemetry. Use when optimising speed or cost, or when adding telemetry fields.
---

# Performance and telemetry

- Every agent turn writes a `turn_telemetry` row (`observability.PolicyTurnTelemetry`, saved by
  `services/agent_bridge.agent_turn_logger`): route, evidence ids, first-token time, total latency, model, rounds,
  prompt / output / reasoning / cached tokens, tools used, card types.
- Measure before and after every change; report p50 and p95, not only averages.
- Do not trade answer accuracy for latency.
- Prompt caching: the static prefix is cached explicitly (`llm_loop._EXPLICIT_CACHES`, about 55 minutes). Check that
  `cached_tokens` is above 0 rather than assuming the cache works.
- Gemini quota is per Google Cloud project, not per key. Spread real-model eval runs across days on the free quota;
  never enable billing without approval.
- Schema changes to `turn_telemetry` need an Alembic migration (`backend/alembic/versions/`) and a docs update.
