import { expect, test } from "@playwright/test";
test("live status, keyboard details and theme", async ({ page }, testInfo) => {
  await page.goto("/");
  await expect(page.getByText("All systems operational")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: testInfo.outputPath("status.png"),
    fullPage: true,
  });
  const row = page.locator("summary").first();
  await row.press("Enter");
  await expect(page.getByText("GET /api/v1/health/live")).toBeVisible();
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Use light theme" }),
  ).toBeVisible();
});
test("keyboard retry recovers after a failed readiness request", async ({
  page,
}) => {
  await page.route(
    "**/health/ready",
    (route) =>
      route.fulfill({
        status: 503,
        json: {
          status: "not_ready",
          checks: { database: "error", schema: "skipped" },
        },
      }),
    { times: 1 },
  );
  await page.goto("/");
  await expect(page.getByText("Skipped")).toBeVisible();
  await page.getByRole("button", { name: "Retry" }).press("Enter");
  await expect(page.getByText("All systems operational")).toBeVisible();
});
