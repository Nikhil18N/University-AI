/*
 * Voice typing in the widget (Dec 2026). The browser's speech recognition is replaced by a stand-in the test drives:
 * words show while the student speaks, a second listening turn adds to the first (before, each result replaced the
 * box and earlier words vanished), a tap or a silence stops it, typing takes over, and the student's chat language
 * is used. The API is mocked.
 */
import { expect, test, type Page } from "@playwright/test";
import { mockApi } from "./mockApi";

declare global {
  interface Window {
    __voice: {
      count: () => number;
      last: () => { lang: string; continuous: boolean; calls: string[] };
      say: (phrases: [string, boolean][]) => void;
      end: () => void;
      fail: (error: string) => void;
    };
  }
}

async function fakeSpeech(page: Page, supported = true) {
  await page.addInitScript((supported) => {
    const w = window as any;
    delete w.SpeechRecognition;
    delete w.webkitSpeechRecognition;
    if (!supported) return;
    const all: any[] = [];
    class FakeRecognition {
      lang = "";
      continuous = false;
      interimResults = false;
      maxAlternatives = 0;
      onresult: any = null;
      onerror: any = null;
      onend: any = null;
      calls: string[] = [];
      constructor() { all.push(this); }
      start() { this.calls.push("start"); }
      stop() { this.calls.push("stop"); }
      abort() { this.calls.push("abort"); }
    }
    w.SpeechRecognition = FakeRecognition;
    const last = () => all[all.length - 1];
    w.__voice = {
      count: () => all.length,
      last: () => ({ lang: last().lang, continuous: last().continuous, calls: [...last().calls] }),
      say: (phrases: [string, boolean][]) =>
        last().onresult?.({ results: phrases.map(([t, isFinal]) => Object.assign([{ transcript: t }], { isFinal })) }),
      end: () => last().onend?.(),
      fail: (error: string) => last().onerror?.({ error }),
    };
  }, supported);
}

async function open(page: Page, language = "en", script = "Latn") {
  await mockApi(page, {
    "/api/v1/agent/language-preferences": (route) =>
      route.fulfill({ json: { status: "ok", preferences: { preferred_language: language, preferred_script: script,
        auto_language_switch: true, language_lock: false, onboarding: "done" } } }),
  });
  await page.goto("/?mode=widget");
  await expect(page.getByText("Quick start").first()).toBeVisible();
}

const box = (page: Page) => page.getByRole("textbox", { name: "Ask SRU Buddy" });
const mic = (page: Page) => page.getByRole("button", { name: "Voice typing", exact: true });
const stopMic = (page: Page) => page.getByRole("button", { name: "Stop voice typing" });
const status = (page: Page) => page.locator(".sru-voice-status");

test.describe("on a phone", () => {
  // an Android phone: its user agent makes recognition end after a pause, as phones do
  test.use({
    viewport: { width: 390, height: 760 }, isMobile: true, hasTouch: true,
    userAgent: "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
  });

  test("words show while speaking and a second turn adds to the first", async ({ page }) => {
    await fakeSpeech(page);
    await open(page);

    await box(page).fill("Fees for B.Tech");
    await mic(page).click();
    await expect(stopMic(page)).toBeVisible();
    await expect(status(page)).toHaveText(/Listening/);
    expect(await page.evaluate(() => window.__voice.last())).toMatchObject({ lang: "en-IN", continuous: false });

    await page.evaluate(() => window.__voice.say([["and hostel", false]]));
    await expect(box(page)).toHaveValue("Fees for B.Tech and hostel"); // live preview
    await page.evaluate(() => window.__voice.say([["and hostel fees", true]]));
    await page.evaluate(() => window.__voice.end()); // the student stopped talking
    await expect(mic(page)).toBeVisible();
    await expect(box(page)).toHaveValue("Fees for B.Tech and hostel fees");
    await expect(status(page)).toHaveText("");

    // tap again and say more: it is added, nothing vanishes
    await mic(page).click();
    await page.evaluate(() => window.__voice.say([["for 2027", true]]));
    await page.evaluate(() => window.__voice.end());
    await expect(box(page)).toHaveValue("Fees for B.Tech and hostel fees for 2027");
    expect(await page.evaluate(() => window.__voice.count())).toBe(2);
  });

  test("a tap on stop ends it and keeps the words", async ({ page }) => {
    await fakeSpeech(page);
    await open(page);
    await mic(page).click();
    await page.evaluate(() => window.__voice.say([["hostel in time", false]]));
    await stopMic(page).click();
    await expect(mic(page)).toBeVisible();
    expect((await page.evaluate(() => window.__voice.last())).calls).toContain("stop");
    await page.waitForTimeout(1700); // the browser never sent its end event
    await expect(box(page)).toHaveValue("hostel in time");
  });

  test("typing takes over and a late result does not overwrite it", async ({ page }) => {
    await fakeSpeech(page);
    await open(page);
    await mic(page).click();
    await page.evaluate(() => window.__voice.say([["placement", false]]));
    await box(page).press("End");
    await box(page).pressSequentially(" record");
    await expect(mic(page)).toBeVisible();
    expect((await page.evaluate(() => window.__voice.last())).calls).toContain("abort");
    await page.evaluate(() => window.__voice.say([["placements of CSE", true]]));
    await expect(box(page)).toHaveValue("placement record");
  });

  test("a blocked microphone gets a plain reason and the box is unchanged", async ({ page }) => {
    await fakeSpeech(page);
    await open(page);
    await box(page).fill("My question");
    await mic(page).click();
    await page.evaluate(() => window.__voice.fail("not-allowed"));
    await page.evaluate(() => window.__voice.end());
    await expect(status(page)).toContainText("microphone is blocked");
    await expect(box(page)).toHaveValue("My question");
  });

  test("listens in the student's language", async ({ page }) => {
    await fakeSpeech(page);
    await open(page, "te", "Telu");
    await page.getByRole("button", { name: "Voice typing", exact: true }).click();
    expect((await page.evaluate(() => window.__voice.last())).lang).toBe("te-IN");
  });

  test("no mic button where the browser has no speech recognition", async ({ page }) => {
    await fakeSpeech(page, false);
    await open(page);
    await expect(box(page)).toBeVisible();
    await expect(page.locator(".sru-widget-voice-btn")).toHaveCount(0);
  });
});

test.describe("on a laptop", () => {
  test.use({ viewport: { width: 1280, height: 800 } });

  test("keeps listening through a short pause and stops after a silence", async ({ page }) => {
    await fakeSpeech(page);
    await open(page);
    await mic(page).click();
    expect((await page.evaluate(() => window.__voice.last())).continuous).toBe(true);
    await page.evaluate(() => window.__voice.say([["what is the", true], ["placement record", false]]));
    await expect(box(page)).toHaveValue("what is the placement record");
    await page.waitForTimeout(1500);
    await expect(stopMic(page)).toBeVisible(); // a short pause does not stop it
    await expect(mic(page)).toBeVisible({ timeout: 4000 }); // ~3 s without new words does
    expect((await page.evaluate(() => window.__voice.last())).calls).toContain("stop");
    await page.evaluate(() => window.__voice.end());
    await expect(box(page)).toHaveValue("what is the placement record");
  });
});
