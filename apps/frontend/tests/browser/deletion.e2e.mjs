import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("cancel safely, confirm deletion and end access in both tabs", async ({
  page,
  context,
}, info) => {
  test.skip(
    process.env.DISPOSABLE_REGISTRATION !== "1",
    "Disposable accounts only",
  );
  const email = `test-${randomUUID()}@example.com`;
  const password = randomUUID();
  await page.goto("/register");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("link", { name: "Sign in", exact: true }).click();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  const other = await context.newPage();
  await other.goto("/login");
  await expect(other.getByText(email, { exact: true })).toBeVisible();
  const panel = page.locator("summary", { hasText: "Delete account" });
  const input = page.getByLabel("Password to confirm deletion");
  const confirm = page.getByRole("checkbox", {
    name: /deleting my account is permanent/,
  });
  const submit = page.getByRole("button", {
    name: "Permanently delete account",
  });
  await panel.click();
  await expect(submit).toBeDisabled();
  await input.fill(password);
  await confirm.check();
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await expect(panel).toBeFocused();
  await panel.press("Enter");
  await expect(input).toHaveValue("");
  await expect(confirm).not.toBeChecked();
  await expect(submit).toBeDisabled();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: info.outputPath("deletion.png"),
    fullPage: true,
  });
  await input.fill(password);
  await confirm.check();
  await submit.click();
  await expect(page.getByText(/Account deletion requested/)).toBeVisible();
  await expect(
    other.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
  expect(
    (await context.cookies()).some((c) => c.name === "navigator_refresh"),
  ).toBe(false);
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
});
