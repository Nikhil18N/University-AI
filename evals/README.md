# SRU Buddy evals (development only)

Real-model evaluation tooling. Nothing here ships to production or runs on Render/Vercel.

* `promptfoo` is pinned to an exact version (0.125.1, MIT) in `package.json`. Install with `npm ci` in this folder.
* Set `PROMPTFOO_DISABLE_TELEMETRY=1` when running it, so no usage data leaves the machine.
* Test data must be synthetic: invented student names, phone numbers from a test range, no real chats.
* `npm audit` reports 5 moderate advisories in promptfoo's own dependencies (`@hono/node-server`, `glob`,
  `minimatch`). They affect only this dev tool on a developer machine or CI runner, not the product. Re-check when
  upgrading promptfoo.

The golden question set, the resumable runner and the promptfoo config are added by the P0-1 pull request.
