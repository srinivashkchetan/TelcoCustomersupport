import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

// Smoke + accessibility e2e. Run against the dev server with the FastAPI
// backend up (or a mocked /api). Covers the launcher, the disclosure notice,
// and a basic WCAG scan (PRD §9.3).

test("opens the chat panel and shows the AI disclosure", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /ask novacell/i }).click();
  await expect(page.getByText(/chatting with NovaCell’s AI assistant/i)).toBeVisible();
});

test("has no critical accessibility violations when open", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /ask novacell/i }).click();
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa"])
    .analyze();
  const serious = results.violations.filter((v) =>
    ["serious", "critical"].includes(v.impact ?? ""),
  );
  expect(serious).toEqual([]);
});

// TODO: add fixtures that stub /api/chat/stream to assert the abstain,
// boundary, and escalation render paths (UI-8/9/10).
