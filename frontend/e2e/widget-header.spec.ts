/*
 * Widget header and welcome message (Dec 2026). Students were confused by the profile button ("Student Profile &
 * Settings", which opened "My details"): details are given once in the chat's own form, so the button is gone.
 * The fixed welcome greeting is not an answer, so it has no Copy / Good response / Poor response row.
 * The API is mocked.
 */
import { expect, test } from "@playwright/test";
import { mockApi } from "./mockApi";

test.use({ isMobile: true, hasTouch: true, viewport: { width: 390, height: 760 } });

test("widget header has no profile button and the welcome greeting has no copy or rating buttons", async ({ page }) => {
  await mockApi(page, {
    "/api/v1/agent/language-preferences": (route) =>
      route.fulfill({ json: { status: "ok", preferences: { preferred_language: "en", preferred_script: "Latn",
        auto_language_switch: true, language_lock: false, onboarding: "done" } } }),
  });
  await page.goto("/?mode=widget");

  const header = page.locator(".sru-widget-header");
  await expect(header.getByRole("button", { name: "Close" })).toBeVisible();
  await expect(header.getByRole("button", { name: "Fee Calculator" })).toBeVisible();
  await expect(header.getByRole("button", { name: "Reset Chat" })).toBeVisible();
  await expect(header.getByRole("button", { name: /profile|my details/i })).toHaveCount(0);
  await expect(header.locator(".sru-widget-hdr-btn")).toHaveCount(4); // language, calculator, reset, close

  await expect(page.getByText("Quick start").first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Copy message" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Good response" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Poor response" })).toHaveCount(0);
});
