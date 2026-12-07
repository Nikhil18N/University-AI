// Checks for revoked sessions (src/utils/revokedSession.ts).
//   npm run test:revoked
// Session IDs from the conversation exports in the git history are refused by the API with HTTP 410
// {"code": "session_revoked"}. The widget then starts a new session and reloads once; nothing else changes.
import assert from "node:assert/strict";
import {
  installRevokedSessionGuard,
  isRevokedSessionResponse,
  recoverFromRevokedSession,
  SESSION_REVOKED_CODE,
} from "../src/utils/revokedSession.ts";

let passed = 0;
const ok = (cond, label) => {
  assert.ok(cond, label);
  passed++;
};
const API = "https://api.example.test";
const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
const memoryStorage = () => {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) };
};

// --- isRevokedSessionResponse --------------------------------------------------------------------------------------
ok(await isRevokedSessionResponse(json(410, { code: SESSION_REVOKED_CODE, detail: "x" })), "410 session_revoked is detected");
ok(!(await isRevokedSessionResponse(json(410, { detail: "Gone" }))), "Another 410 is not a revoked session");
ok(!(await isRevokedSessionResponse(json(200, { code: SESSION_REVOKED_CODE }))), "A 200 is never a revoked session");
ok(!(await isRevokedSessionResponse(new Response("not json", { status: 410 }))), "A 410 without JSON is ignored");
{
  const res = json(410, { code: SESSION_REVOKED_CODE });
  await isRevokedSessionResponse(res);
  ok((await res.json()).code === SESSION_REVOKED_CODE, "The caller can still read the body afterwards");
}

// --- recoverFromRevokedSession -------------------------------------------------------------------------------------
{
  const storage = memoryStorage();
  let fresh = 0, reloads = 0, t = 1_000_000;
  const deps = { storage, startFresh: () => { fresh++; return "new-session"; }, reload: () => { reloads++; }, now: () => t };
  ok(recoverFromRevokedSession(deps) && fresh === 1 && reloads === 1, "A revoked session starts a new session and reloads");
  t += 5_000;
  ok(!recoverFromRevokedSession(deps) && fresh === 1 && reloads === 1, "…but not again right after the reload (no loop)");
  t += 61_000;
  ok(recoverFromRevokedSession(deps) && reloads === 2, "…and again after a minute");
}

// --- installRevokedSessionGuard ------------------------------------------------------------------------------------
{
  let recovered = 0;
  const answers = {
    [`${API}/api/v1/agent/profile?session_id=old`]: () => json(410, { code: SESSION_REVOKED_CODE }),
    [`${API}/api/v1/agent/profile?session_id=ok`]: () => json(200, { status: "ok" }),
    ["https://other.example.test/x"]: () => json(410, { code: SESSION_REVOKED_CODE }),
  };
  const target = { fetch: async (input) => answers[typeof input === "string" ? input : input.url]() };
  installRevokedSessionGuard(API, target, () => { recovered++; return true; });
  installRevokedSessionGuard(API, target, () => { recovered += 100; return true; });   // installed once only

  const res = await target.fetch(`${API}/api/v1/agent/profile?session_id=old`);
  ok(res.status === 410 && recovered === 1, "An API 410 session_revoked starts recovery once, and the caller still gets the response");
  await target.fetch(`${API}/api/v1/agent/profile?session_id=ok`);
  ok(recovered === 1, "Normal API answers do nothing");
  await target.fetch("https://other.example.test/x");
  ok(recovered === 1, "Other sites' answers are ignored");
  await target.fetch(new Request(`${API}/api/v1/agent/profile?session_id=old`));
  ok(recovered === 2, "A Request object is checked too");
}

console.log(`revoked session: ${passed} checks passed`);
