import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("sign in, resolve a settings conflict, export saved data and sign out", async ({
  page,
  context,
}, info) => {
  test.skip(
    process.env.DISPOSABLE_REGISTRATION !== "1",
    "Isolated accounts only",
  );
  const email = `test-${randomUUID().slice(0, 8)}@example.com`;
  const password = randomUUID();
  await page.goto("/register");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("link", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: info.outputPath("login.png"), fullPage: true });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByLabel("Email address").fill(email.toUpperCase());
  const input = page.getByLabel("Password", { exact: true });
  await input.fill("incorrect-password");
  await input.press("Enter");
  await expect(page.locator("form").getByRole("alert")).toHaveText(
    "Email or password is incorrect.",
  );
  await expect(input).toHaveValue("");
  await input.fill(password);
  await input.press("Enter");
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  const cookie = async () =>
    (await context.cookies()).find((c) => c.name === "navigator_refresh");
  const before = await cookie();
  expect(before?.httpOnly).toBe(true);
  expect(before?.sameSite).toBe("Strict");
  expect(
    await page.evaluate(
      () =>
        document.cookie.includes("navigator_refresh") ||
        [...Object.keys(localStorage), ...Object.keys(sessionStorage)].some(
          (k) => /token|csrf|refresh/i.test(k),
        ),
    ),
  ).toBe(false);
  const other = await context.newPage();
  await Promise.all([page.reload(), other.goto("/login")]);
  for (const tab of [page, other])
    await expect(tab.getByText(email, { exact: true })).toBeVisible();
  expect((await cookie())?.value !== before?.value).toBe(true);
  await expect(page.getByRole("radio", { name: "System" })).toBeChecked();
  await expect(
    page.getByRole("button", { name: "Save changes" }),
  ).toBeDisabled();
  await other.getByLabel("Regional format").selectOption("en-GB");
  await page.getByText("Dark", { exact: true }).click();
  await expect(page.locator(".screen")).toHaveClass(/dark/);
  await page.getByRole("button", { name: "Discard" }).click();
  await expect(page.getByRole("radio", { name: "System" })).toBeChecked();
  await page.getByText("Dark", { exact: true }).click();
  await page.getByLabel("Regional format").selectOption("en-IN");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Settings saved.")).toBeVisible();
  await other.getByRole("button", { name: "Save changes" }).click();
  await expect(
    other.getByText(/Settings changed in another tab/),
  ).toBeVisible();
  await expect(other.getByLabel("Regional format")).toHaveValue("en-GB");
  await other.getByRole("button", { name: "Load latest settings" }).click();
  await expect(other.getByLabel("Regional format")).toHaveValue("en-IN");
  await expect(other.getByRole("radio", { name: "Dark" })).toBeChecked();
  await page.reload();
  await expect(page.getByRole("radio", { name: "Dark" })).toBeChecked();
  await expect(page.getByLabel("Regional format")).toHaveValue("en-IN");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: info.outputPath("settings.png"),
    fullPage: true,
  });
  await page.locator("summary", { hasText: "Export account data" }).click();
  const confirm = page.getByLabel("Current password");
  await confirm.fill(password);
  await confirm.press("Enter");
  const downloadButton = page.getByRole("button", { name: "Download JSON" });
  await expect(downloadButton).toBeEnabled({ timeout: 15000 });
  await expect(confirm).toHaveCount(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: info.outputPath("export.png"),
    fullPage: true,
  });
  const pending = page.waitForEvent("download");
  await downloadButton.click();
  const file = await pending;
  expect(file.suggestedFilename()).toBe("career-navigator-account.json");
  let raw = "";
  for await (const chunk of await file.createReadStream()) raw += chunk;
  const archive = JSON.parse(raw);
  expect(archive.account.email).toBe(email);
  expect(archive.settings).toEqual({
    theme: "dark",
    locale: "en-IN",
    revision: 2,
  });
  expect(
    raw.includes(password) || /token|password|csrf|session_id/i.test(raw),
  ).toBe(false);
  await page.route("**/api/v1/downloads/*", (route) =>
    route.fulfill({ status: 410, json: {} }),
  );
  await downloadButton.click();
  await expect(page.getByText(/This export expired/)).toBeVisible();
  await expect(confirm).toHaveValue("");
  await other.getByRole("button", { name: "Sign out" }).click();
  for (const tab of [page, other])
    await expect(
      tab.getByRole("heading", { name: "Welcome back" }),
    ).toBeVisible();
  expect((await cookie()) === undefined).toBe(true);
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
});
