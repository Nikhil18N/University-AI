import type { Page, Route } from "@playwright/test";
import feeConfig from "../src/data/feeConfig.json" with { type: "json" };
import engine from "./fixtures/engine-btech-cse-92.json" with { type: "json" };

export const API = "http://api.sru.test";
export const ENGINE = engine as { by_hostel: Record<string, any> };

type Handler = (route: Route, body: any) => Promise<void> | void;

/** Answer the widget's API calls locally. `handlers` override a path; everything else gets a harmless reply. */
export async function mockApi(page: Page, handlers: Record<string, Handler> = {}) {
  await page.route(`${API}/**`, async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    let body: any = null;
    try {
      body = route.request().postDataJSON();
    } catch {
      body = null;
    }
    if (handlers[path]) return handlers[path](route, body);
    switch (path) {
      case "/api/v1/agent/fee-config":
        return route.fulfill({ json: feeConfig });
      case "/api/v1/agent/welcome-actions":
        return route.fulfill({ json: { heading: "Quick start", items: [] } });
      case "/api/v1/agent/chat-ads":
        return route.fulfill({ json: { rotate_seconds: 8, items: [] } });
      default:
        return route.fulfill({ status: 404, json: { detail: "not mocked" } });
    }
  });
}

/** The fee engine's answer for B.Tech CSE at 92% (any other request is a test error). */
export function engineAnswer(body: any) {
  if (body?.program !== "btech_cse" || Number(body?.percent) !== 92 || body?.transport) {
    throw new Error(`unexpected calculate request ${JSON.stringify(body)}`);
  }
  const ans = ENGINE.by_hostel[body.hostel || "none"];
  if (!ans) throw new Error(`no engine answer for hostel ${body.hostel}`);
  return ans;
}

/** Fulfil a route, ignoring the error raised when the page already aborted the request. */
export async function settle(route: Route, response: Parameters<Route["fulfill"]>[0]) {
  try {
    await route.fulfill(response);
  } catch {
    /* the request was cancelled by the page (a newer one replaced it) */
  }
}

/** A Server-Sent Events body for /api/v1/agent/stream: the answer as tokens, then the done event. */
export function sseAnswer(answer: string, extra: Record<string, unknown> = {}) {
  const done = {
    type: "done", answer, tools_used: [], sources: [], suggestions: [], cards: [],
    conversation_id: "00000000-0000-4000-8000-000000000001",
    message_id: crypto.randomUUID(), user_message_id: crypto.randomUUID(), ...extra,
  };
  return [{ type: "start" }, { type: "token", delta: answer }, done]
    .map((e) => `data: ${JSON.stringify(e)}\n\n`).join("");
}
