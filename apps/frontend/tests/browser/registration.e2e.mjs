import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("form is reachable and rejects a short password locally", async ({
  page,
}, testInfo) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Register" }).click();
  await expect(
    page.getByRole("heading", { name: "Create your account" }),
  ).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: testInfo.outputPath("registration.png"),
    fullPage: true,
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByLabel("Email address").fill("example@example.com");
  await page.getByLabel("Password", { exact: true }).fill("short");
  await page.getByRole("button", { name: "Show password" }).click();
  await expect(page.getByLabel("Password", { exact: true })).toHaveAttribute(
    "type",
    "text",
  );
  await page.getByRole("button", { name: "Create account" }).click();
  // Next.js also announces navigation through a page-level alert.
  await expect(page.locator("form").getByRole("alert")).toContainText(
    "15 to 128",
  );
  await expect(page.getByLabel("Password", { exact: true })).toBeFocused();
});

test("create a synthetic account and reject a duplicate", async ({ page }) => {
  test.skip(
    process.env.DISPOSABLE_REGISTRATION !== "1",
    "Run in the isolated Compose integration suite",
  );
  const email = `test-${randomUUID()}@example.com`;
  const submit = async (address) => {
    await page.goto("/register");
    await page.getByLabel("Email address").fill(address);
    const password = page.getByLabel("Password", { exact: true });
    await password.fill(randomUUID());
    await password.press("Enter");
  };
  await submit(email);
  await expect(
    page.getByRole("heading", { name: "Account created" }),
  ).toBeVisible();
  await expect(page.getByLabel("Password", { exact: true })).toHaveCount(0);
  await expect(
    page.getByRole("link", { name: "Return to system status" }),
  ).toHaveAttribute("href", "/");
  await submit(email.toUpperCase());
  await expect(page.locator("form").getByRole("alert")).toContainText(
    "email is unavailable",
  );
});
