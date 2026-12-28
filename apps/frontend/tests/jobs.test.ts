import { afterEach, expect, it, vi } from "vitest";
import { locate } from "../src/app/login/jobs";
import { proxy } from "../src/app/api/v1/session-proxy";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("preserves Unicode source positions and rejects invented phrases", () => {
  expect(locate("🎓 SQL", "SQL")).toEqual([2, 5]);
  expect(locate("🎓 SQL", "Java")).toBeNull();
});

it("restricts matching routes and reconstructs revision locations", async () => {
  vi.stubEnv("WEB_PORT", "3210");
  const id = crypto.randomUUID();
  const origin = "http://127.0.0.1:3210";
  const request = () =>
    new Request(origin, {
      method: "POST",
      body: "{}",
      headers: {
        origin,
        host: "127.0.0.1:3210",
        authorization: "Bearer synthetic",
        "content-type": "application/json",
        "content-length": "2",
      },
    });
  const send = vi
    .fn()
    .mockResolvedValue(Response.json({ id }, { status: 201 }));
  vi.stubGlobal("fetch", send);
  expect((await proxy(request(), "jobs", id + "/../me")).status).toBe(404);
  expect((await proxy(request(), "matches", id + "/revisions")).status).toBe(
    404,
  );
  expect(send).not.toHaveBeenCalled();
  expect(
    (await proxy(request(), "jobs", id + "/revisions")).headers.get("location"),
  ).toBe("/api/v1/jobs/" + id);
});
it("keeps search terms in the POST body and blocks unauthenticated searches", async () => {
  vi.stubEnv("WEB_PORT", "3210");
  const origin = "http://127.0.0.1:3210";
  const body = JSON.stringify({ query: "synthetic" });
  const request = (auth: boolean) =>
    new Request(origin, {
      method: "POST",
      body,
      headers: {
        origin,
        host: "127.0.0.1:3210",
        "content-type": "application/json",
        "content-length": String(body.length),
        authorization: auth ? "Bearer synthetic" : "",
      },
    });
  const send = vi
    .fn()
    .mockResolvedValue(
      Response.json({ results: [], insufficient: true, mode: "lexical-v1" }),
    );
  vi.stubGlobal("fetch", send);
  expect((await proxy(request(false), "search")).status).toBe(401);
  expect((await proxy(request(true), "search", "extra")).status).toBe(404);
  expect(send).not.toHaveBeenCalled();
  const res = await proxy(request(true), "search");
  expect(res.headers.get("cache-control")).toBe("no-store");
  const [url, options] = send.mock.calls[0];
  expect(url.pathname + url.search).toBe("/api/v1/search");
  expect(new TextDecoder().decode(options.body)).toBe(body);
});
