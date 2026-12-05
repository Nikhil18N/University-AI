/*
 * Dec 2026: a widget answer stopped after its first bullet and showed a blinking cursor for good. The connection
 * stayed open but nothing more arrived (a stalled model call or a restarting server), and the chat waited forever,
 * with the send box locked. The widget now gives up on a stream that sends nothing (not even the server's
 * keep-alive) for STREAM_IDLE_MS: the first bullet stays, the student is told the answer was cut off, and can retry.
 *
 * page.route cannot hold a response open, so the stream comes from a small local server that sends the start
 * event and the first bullet, then nothing.
 */
import http from "node:http";
import type { AddressInfo } from "node:net";
import { expect, test } from "@playwright/test";
import { mockApi } from "./mockApi";
import { STREAM_IDLE_MS } from "../src/utils/streamWatchdog";

const FIRST_BULLET = "**Campus facilities:** Spread across a green residential campus";
let server: http.Server;
let streamUrl = "";
const openStreams = new Set<http.ServerResponse>();

test.beforeAll(async () => {
  server = http.createServer((req, res) => {
    const cors = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    };
    if (req.method === "OPTIONS") {
      res.writeHead(204, cors).end();
      return;
    }
    req.resume();
    res.writeHead(200, { ...cors, "Content-Type": "text/event-stream", "Cache-Control": "no-cache" });
    res.write(`data: ${JSON.stringify({ type: "start", conversation_id: "00000000-0000-4000-8000-000000000001" })}\n\n`);
    res.write(`data: ${JSON.stringify({ type: "token", delta: FIRST_BULLET })}\n\n`);
    openStreams.add(res);   // ...and then nothing more: no done event, no keep-alive, the connection stays open
    res.on("close", () => openStreams.delete(res));
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  streamUrl = `http://127.0.0.1:${(server.address() as AddressInfo).port}/api/v1/agent/stream`;
});

test.afterAll(async () => {
  for (const res of openStreams) res.destroy();
  await new Promise<void>((resolve) => server.close(() => resolve()));
});

test("a stream that goes silent ends with Retry instead of a cursor that never stops", async ({ page }) => {
  test.setTimeout(STREAM_IDLE_MS + 45_000);
  await mockApi(page, {
    "/api/v1/agent/profile": (route) =>
      route.fulfill({ json: { status: "ok", profile: { name: "Test Student", phone: "9876543210" } } }),
    "/api/v1/agent/stream": (route) => route.continue({ url: streamUrl }),
  });
  await page.goto("/?mode=widget");

  const box = page.getByRole("textbox", { name: /Ask anything|Ask SRU Buddy/ }).filter({ visible: true }).first();
  await box.fill("Tell me about the campus facilities and student life");
  await box.press("Enter");
  const gate = page.getByRole("region", { name: "Student details" });
  if (await gate.isVisible().catch(() => false)) {
    await gate.getByRole("textbox", { name: "Your Name" }).fill("Test Student");
    await gate.getByRole("button", { name: /Continue/ }).click();
    await gate.getByRole("textbox", { name: "Mobile Number" }).fill("9876543210");
    await gate.getByRole("button", { name: /Continue/ }).click();
  }

  await expect(page.getByText("Campus facilities:").first()).toBeVisible();
  const sentAt = Date.now();
  await expect(page.getByText("The answer was cut off. Please tap Retry.").first())
    .toBeVisible({ timeout: STREAM_IDLE_MS + 15_000 });
  expect(Date.now() - sentAt).toBeGreaterThan(STREAM_IDLE_MS - 5_000);   // not cut while it could still be working
  await expect(page.getByText("Campus facilities:").first()).toBeVisible();   // the part that arrived stays
  await expect(box).toBeEnabled();
  await box.fill("Is there a gym?");
  await expect(box).toHaveValue("Is there a gym?");   // the chat is usable again, not locked by the dead stream
  expect(openStreams.size).toBe(0);                  // the widget closed the dead connection
});
