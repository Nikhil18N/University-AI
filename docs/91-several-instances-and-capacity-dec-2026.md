# 91. Several instances and capacity on Render Pro (Dec 2026)

## Why

The owner's Render workspace is on the Pro plan, which offers horizontal scaling and autoscaling, and asked for
capacity "for 1 lakh students". This page records what one instance holds, what had to change before the backend
can safely run on more than one instance, how to switch, and what actually limits capacity.

## The backend before the switch (read from Render, 12 Dec 2026)

| Setting | Value |
|---|---|
| Service | `University-AI` (university-ai-luwe), web service, Python |
| Instance | 1 CPU / 2 GB (`1c-2g`), **1 instance**, Singapore |
| Disk | none (so more instances are possible: Render cannot scale a service with a disk) |
| Model turns at once | `AGENT_MAX_CONCURRENCY=40` per instance |
| Redis | Upstash (region not shown in the settings; check it in the Upstash console) |
| PostgreSQL | Supabase, session pooler in **eu-west-2 (London)** |

The database is in London and the backend in Singapore, so every database trip crosses that distance. With one
instance most of it is hidden (the server keeps its own copy and writes in the background), but it is the largest
latency cost left. Moving the database next to the backend (Supabase ap-south-1 or ap-southeast-1) is a data
migration and a separate decision.

## Live since 12 Dec 2026 (owner approved: 2 fixed instances, a staging backend, budget unchanged)

| Setting | Value |
|---|---|
| Instances | **2**, fixed (no autoscaling), 1 CPU / 2 GB each, Singapore |
| `AGENT_LOCAL_CACHE` | `false` (set before the second instance started) |
| Health check | `/live` (process only: no database, Redis or model call). Render sends traffic only to instances that answer it and restarts one that stops answering |
| `AI_DAILY_TURN_BUDGET` | 60,000 (kept; see "What limits capacity") |
| Previews | off (no PR previews for the site or the backend) |

Checked before the second instance started: the release browser journey (12th marks → scholarship → hostel → share
→ reopen) passed against two backend processes with `AGENT_LOCAL_CACHE=false` behind a round-robin proxy (39
requests, 20 and 19 per process), and four messages of one chat sent at the same instant through that proxy were all
saved, each followed by its own reply. In production both instances then served chat turns with no lock or Redis
errors in the logs.

To go back to one instance: scale to 1, then set `AGENT_LOCAL_CACHE=true` and deploy (faster on one instance).

## Staging (created 12 Dec 2026, not live until its keys are added)

| Service | URL | Deploys |
|---|---|---|
| `University-AI-staging` (backend, smallest paid instance, 512 MB) | https://university-ai-staging.onrender.com | every merge to `main` (production stays manual) |
| `srubuddy-staging` (static site, free) | https://srubuddy-staging.onrender.com | every merge to `main`, talks only to the staging backend |

The staging backend runs `alembic upgrade head` before each deploy (Render pre-deploy command), so a migration is
tried on staging before production. It has the production settings that are not secret, `APP_ENV=staging`, a
2,000-turn daily budget, 10 model turns at once and CORS for the staging site only.

It has no secrets yet: its first deploy built and then stopped at the migration (no database), and the service is
**suspended** (not billed) until the owner adds, in Render → University-AI-staging → Environment:

| Variable | What to use |
|---|---|
| `DATABASE_URL` | a **separate** database (for example a new Supabase project in Mumbai or Singapore), never the production one |
| `REDIS_URL` | a **separate** Redis database (for example a new Upstash database). Sharing production Redis would mix staging and production chats, locks and limits |
| `GEMINI_API_KEYS` | a key from a separate Google Cloud project if possible, so staging tests do not use the production quota |
| `ADMIN_API_KEY` | a new long random value (24+ characters), different from production |

Then "Resume service" and Manual Deploy → "Deploy latest commit". Staging is billed while it runs; suspend it in
Render when not in use.

## What was unsafe with several instances, and the fix

Render spreads requests over instances with no stickiness, so two messages from one student can reach different
instances. `AGENT_LOCAL_CACHE=true` (one process) keeps each student's profile, history and conversation state in
the process; with two instances one of them would answer from an old copy. `AGENT_LOCAL_CACHE=false` already made
Redis the shared copy; this change fixes what that switch did not cover:

| Per-process state | Problem with several instances | Fix |
|---|---|---|
| Per-conversation turn lock (`router._conv_lock`) | two quick messages of one conversation could run at once on two instances and overwrite each other's state | `memory.shared_lock`: a Redis lock (`SET NX PX`, released only by its holder) taken inside the in-process lock. Fails open: Redis down or 45 s wait → the turn runs anyway; the lock ends by itself after 90 s |
| "No write when nothing changed" for conversation state (`_state_saved`) and profiles (`agent_profile_store._last_saved`) | an instance could skip a database write because it alone remembered writing that value, while another instance wrote a newer one since | the skip applies only with `AGENT_LOCAL_CACHE=true` |
| Startup seeding lock `sru:startup_seed_lock` | each instance has its own search index, but the lock was shared: the second instance skipped building its own | one lock per machine (`sru:startup_seed_lock:<hostname>`); workers on one machine still share one |
| Redis trips per turn | with the local copy off, one turn read the same keys 15-21 times and wrote 3-12 times, each a round trip before the answer | `memory.turn_reads()`: inside a turn (which the lock keeps alone in its conversation) each key is read once, and the changed keys go to Redis together in one pipelined round trip when the turn ends, before the lock is released |

Measured locally (three-turn hostel conversation, scripted model, local Redis), Redis commands per turn:

| Mode | Turn 1 | Turn 2 | Turn 3 |
|---|---:|---:|---:|
| One instance (`AGENT_LOCAL_CACHE=true`), during the turn | 10 | 0 | 1 |
| Several instances, before this change | 36 | 21 | 25 |
| Several instances, after (3 reads + lock + 1 batched write) | 17 | 9 | 11 |

The counts after the change include the batched write and the lock. The reads on the answer path dropped from
15–21 to 2 `GET` and 1 `MGET`. What this costs in time depends on the distance to Upstash (one trip each).

Already shared and unaffected: per-IP and daily AI limits (Redis when the local copy is off), the FAQ answer cache,
edit/reply snapshots, chat settings (re-read from the database every few seconds), uploaded images (keyed by
content). Per-instance and fine: the Gemini key ring's rate-limit memory and the 40-turn gate (so the total is
40 × instances, against one shared Gemini quota).

## How to run two or more instances

1. Set `AGENT_LOCAL_CACHE=false` on the backend and deploy. Check a few chats (memory, edit, reply, fee card).
2. Then raise the instance count (Render → service → Scaling), or turn on autoscaling with a minimum of 2.
3. To go back: one instance, then `AGENT_LOCAL_CACHE=true` (faster on one instance).

Never run more than one instance with `AGENT_LOCAL_CACHE=true`.

Known limits (not changed here):

- Documents uploaded in the admin panel go into the search index of the instance that received the upload, and
  the file is kept on that instance's disk. They are lost on every deploy even with one instance. Handbook files in
  the repository are the reliable way to add knowledge.
- If the database is down, the "continue your previous chat" offer can only find a conversation that one process
  remembers, so with several instances it is not offered (`test_memory_fallback_keeps_the_real_conversation_id`
  checks the one-process behaviour).
- Two tests check one-process speed behaviour (background saves) and fail by design with `AGENT_LOCAL_CACHE=false`.

## What limits capacity

- **Gemini quota, not Render.** One instance runs 40 model turns at once; at about 2.5 s a turn that is about 16 turns
  a second on paper (not measured under real load). Every instance shares the same Gemini keys, whose limits apply
  per Google Cloud project. The understanding pass (docs/90) adds one lite call per model-written turn.
- **The daily budget.** `AI_DAILY_TURN_BUDGET` is 60,000 turns. "1 lakh students a day" at about 5 messages each is
  about 5 lakh messages; that needs the budget and the Gemini quota raised together.
- **Concurrent vs daily.** 1 lakh students in a day is not 1 lakh at the same moment; size instances for the peak
  minute.
- **Autoscaling reacts to CPU and memory.** A turn mostly waits for Gemini, so CPU can stay low while turns queue at
  the 40-turn gate. For known peaks (results day, a campaign) set the instance count by hand beforehand.

## Render Pro features and what they give here

| Feature | Use here |
|---|---|
| Horizontal scaling / autoscaling | 2 fixed instances since 12 Dec 2026 (autoscaling not used: it follows CPU, which stays low while turns wait for Gemini) |
| Full-stack previews | not used: a backend preview is a billed instance and, with production settings, would write to the real database; site previews would send test chats to the production backend |
| Isolated environments | staging backend and site (see "Staging"); its own database, Redis and keys |
| OIDC, audit logs, AWS PrivateLink | security and administration; no capacity. PrivateLink does not apply to Supabase |
| 25 GB bandwidth | chat text is small; enough |
| Health checks / zero-downtime deploys | `/live` on the backend; a new instance gets traffic only after it answers |

## Tests

`tests/test_multi_instance.py`: no Redis touched with one process; one turn at a time across "instances"; a lock that
ran out is not released by its old holder; the reply never waits forever or fails on the lock; conversation turns
take the shared lock; conversation state and profiles always reach the database with several instances; one turn
reads each key once and writes once at the end; after the turn reads and writes go straight to Redis.
