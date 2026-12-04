/* The widget shows the release and its Beta tag (Dec 2026: the tag had disappeared with a plain "4.19.0"). */
import { expect, test } from "@playwright/test";
import { APP_VERSION, APP_VERSION_BASE, IS_BETA } from "../src/version";
import { mockApi } from "./mockApi";

test("the widget shows the version with its Beta tag", async ({ page }) => {
  expect(IS_BETA).toBe(true);
  expect(APP_VERSION).toMatch(/-beta/);
  await mockApi(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Open SRU Buddy AI Assistant" }).click();
  const pill = page.locator(".sru-version-pill").filter({ visible: true }).first();
  await expect(pill).toContainText(`v${APP_VERSION_BASE}`);
  await expect(pill.locator(".sru-version-pill-tag")).toHaveText("Beta");
});
