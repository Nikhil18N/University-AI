# 48 — Beta version tag and developer tooling (v4.19.0-beta.1, 30 Nov 2026)

## Beta version tag
* Version is now `4.19.0-beta.1` (`frontend/src/version.ts`, `frontend/package.json`, `package-lock.json`,
  `backend/app/main.py`).
* **Embedded widget (the surface students use, `?mode=widget` from `public/widget.js`):** the header used to hide the
  version pill (`official-widget.css`). It now shows a **BETA** tag beside "SRU Buddy": 18 px tall, 10 px bold
  uppercase, 8 px from the title, white on a translucent chip with a light border. The full version
  (`4.19.0-beta.1`) is in its tooltip and `aria-label`. The tag's capitals sit on the same centre line as the title's
  capitals, measured from rendered pixels at 4x (a `translateY(-0.5px)` optical correction). The title no longer wraps.
* Full-page app: the ribbon, header, watermark and sidebar pills read **"v4.19.0 Beta"** (`APP_VERSION_LABEL`) and never
  wrap; on phones under 420 px the header pill shows only "Beta" so the title stays on one line.
* `IS_BETA` comes from the version string, so the tag disappears by itself when a release has no `-beta` suffix.
* `APP_BUILD_TITLE` was stuck at "v4.17.0"; it is now built from `APP_VERSION`.

## Developer tools (approved 30 Nov 2026; none of them runs in production)

| Tool | Where | Version | Licence | Why |
| --- | --- | --- | --- | --- |
| Context7 | `.claude/settings.json` enables `context7@claude-plugins-official` from Anthropic's official marketplace | plugin (hosted MCP at mcp.context7.com) | per its repository | Current docs for google-genai, FastAPI, React and Vite while coding |
| Playwright MCP | `.mcp.json` (project scope) | `@playwright/mcp@0.0.85`, headless | Apache-2.0 (Microsoft) | Exploratory UI checks of the widget; the scripted Playwright checks in `e2e/` stay the reproducible tests |
| promptfoo | `evals/package.json` (dev only) | `0.125.1` | MIT | Real-model evals and red-team tests (P0-1) |

Security choices:
* Exact versions, each published at least two weeks before adoption.
* Playwright MCP may only open local development origins (`--allowed-origins`: localhost / 127.0.0.1 on ports 5173,
  4173 and 8000). Never point it at an admin session holding real data.
* Context7 receives library names and documentation queries, not repository code. An API key is optional
  (`CONTEXT7_API_KEY` in your shell, never committed).
* `.claude/settings.local.json` is git-ignored for personal settings.
* Not installed: the Playwright plugin from the marketplace (it would duplicate `.mcp.json`) and the GitHub plugin
  (GitHub access is already available to the coding agent).

## Project skills (`.claude/skills/`)
Short, repository-specific guides that Claude Code loads when the task matches:
`sru-agent-architecture`, `sru-rag-knowledge`, `sru-memory-state`, `sru-admissions-policy`,
`sru-security-privacy`, `sru-performance-telemetry`, `sru-ai-evaluation`.

## How to use
1. Open the repository in Claude Code and accept the project MCP server and plugin when asked.
2. `claude mcp list` shows `playwright`; `/plugin` shows `context7` enabled.
3. Evals: `cd evals && npm ci`.

## Rollback
Revert this PR. Nothing in the backend or the database changes; the frontend change is labels only.
