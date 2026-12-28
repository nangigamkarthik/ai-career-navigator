import { afterEach, expect, it, vi } from "vitest";
import { proxy } from "../src/app/api/v1/session-proxy";
import { parseEntry, planning } from "../src/app/login/career-fields";

const origin = "http://localhost:3210";

function request(method: string, fields?: Record<string, unknown>) {
  vi.stubEnv("WEB_PORT", "3210");
  const body = fields ? JSON.stringify(fields) : undefined;
  return new Request(origin + "/api/v1/profile", {
    method,
    body,
    headers: {
      host: "localhost:3210",
      origin,
      "sec-fetch-site": "same-origin",
      authorization: "Bearer synthetic",
      cookie: "unrelated=secret",
      "content-type": "application/json",
      "content-length": String(body?.length ?? 0),
      "if-match": '"2"',
    },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("rejects unexpected collection paths and verbs before forwarding", async () => {
  vi.stubGlobal("fetch", vi.fn());
  for (const path of [
    "../me",
    "skills/../../me",
    "confirm/other",
    "achievements/invalid",
    "auth",
  ]) {
    expect((await proxy(request("GET"), "profile", path)).status).toBe(404);
  }
  expect((await proxy(request("DELETE"), "profile", "")).status).toBe(404);
  expect(fetch).not.toHaveBeenCalled();
});

it("forwards the profile revision without cookies and masks conflict details", async () => {
  const upstream = vi
    .fn()
    .mockResolvedValue(
      Response.json(
        { error: { code: "stale_profile", message: "private detail" } },
        { status: 409 },
      ),
    );
  vi.stubGlobal("fetch", upstream);
  const result = await proxy(
    request("POST", { name: "plan" }),
    "profile",
    "projects",
  );
  expect(result.status).toBe(409);
  expect(result.headers.get("cache-control")).toBe("no-store");
  const body = await result.json();
  expect(body.error.code).toBe("stale_profile");
  expect(body.error.message).not.toContain("private detail");
  const init = upstream.mock.calls[0][1];
  expect(init.headers.get("if-match")).toBe('"2"');
  expect(init.headers.has("cookie")).toBe(false);
  expect(init.headers.get("authorization")).toBe("Bearer synthetic");
});

it("keeps proposed work out of the confirmation list", () => {
  const form = new FormData();
  form.set("status", "proposed");
  form.set("name", "Timetable");
  form.set("description", "Draft");
  const data = parseEntry("projects", form);
  expect(
    planning({
      data,
      collection: "projects",
      revision: 1,
      id: crypto.randomUUID(),
      created_at: new Date().toISOString(),
      confirmed_at: null,
      source: "manual",
    }),
  ).toBe(true);
});

it("converts a blank skill rating to null and rejects reversed date ranges", () => {
  const form = new FormData();
  form.set("skill_id", crypto.randomUUID());
  expect(parseEntry("skills", form)).toMatchObject({ level: null });
  form.set("level", "4");
  expect(parseEntry("skills", form)).toMatchObject({ level: 4 });
  form.set("start_date", "2023-03-10");
  form.set("end_date", "2023-01-10");
  expect(() => parseEntry("education", form)).toThrow(/End date/);
});
