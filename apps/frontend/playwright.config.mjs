import { defineConfig } from "@playwright/test";
export default defineConfig({
  workers: 1,
  testDir: "./tests/browser",
  testMatch: "**/*.e2e.mjs",
  use: {
    baseURL: "http://127.0.0.1:" + (process.env.WEB_PORT ?? "3210"),
    channel: process.env.BROWSER_CHANNEL || undefined,
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1360, height: 900 } } },
    { name: "mobile", use: { viewport: { width: 390, height: 844 } } },
  ],
});
