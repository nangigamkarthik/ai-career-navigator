import { afterEach, expect, it, vi } from "vitest";
import { proxy } from "../src/app/api/v1/session-proxy";

const origin = "http://127.0.0.1:3210";
const refresh = "navigator_refresh=" + "x".repeat(43);
function request(method: string, headers: Record<string, string> = {}) {
  vi.stubEnv("WEB_PORT", "3210");
  return new Request(origin, {
    method,
    headers: {
      host: "127.0.0.1:3210",
      origin,
      "sec-fetch-site": "same-origin",
      cookie: "other=secret; " + refresh,
      ...headers,
    },
  });
}
afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("forwards a confirmed, versioned deletion with bearer credentials and clears the cookie only on acceptance", async () => {
  const proof = JSON.stringify({
    password: crypto.randomUUID(),
    confirm: true,
  });
  const remove = (revision: string) =>
    proxy(
      new Request(origin + "/api/v1/me", {
        method: "DELETE",
        body: proof,
        headers: {
          origin,
          host: "127.0.0.1:3210",
          cookie: refresh,
          authorization: "Bearer synthetic",
          "content-type": "application/json",
          "content-length": String(proof.length),
          "if-match": revision,
        },
      }),
      "me",
    );
  vi.stubEnv("WEB_PORT", "3210");
  const cookie =
    "navigator_refresh=; HttpOnly; SameSite=Strict; Path=/api/v1/auth; Max-Age=0";
  const send = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ error: "private" }, { status: 409 }))
    .mockResolvedValueOnce(
      Response.json({ status: "deleting" }, { status: 202 }),
    )
    .mockResolvedValueOnce(
      Response.json(
        { status: "deleting", extra: "private" },
        { status: 202, headers: { "set-cookie": cookie } },
      ),
    );
  vi.stubGlobal("fetch", send);
  expect((await remove("*")).status).toBe(422);
  expect(send).not.toHaveBeenCalled();
  const stale = await remove('"1"');
  expect(stale.status).toBe(409);
  expect(stale.headers.has("set-cookie")).toBe(false);
  expect((await remove('"2"')).status).toBe(503);
  const result = await remove('"2"');
  const init = send.mock.calls[2][1];
  expect(init.method).toBe("DELETE");
  expect(init.headers.get("authorization")).toBe("Bearer synthetic");
  expect(init.headers.get("if-match")).toBe('"2"');
  expect(init.headers.has("cookie")).toBe(false);
  expect(result.status).toBe(202);
  expect(result.headers.get("set-cookie")).toBe(cookie);
  expect(await result.json()).toEqual({ status: "deleting" });
});

it("limits export paths, credentials and result links to the current job", async () => {
  const id = crypto.randomUUID();
  const read = () => request("GET", { authorization: "Bearer synthetic" });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (_url, init) => {
      expect(init.headers.get("authorization")).toBe("Bearer synthetic");
      expect(init.headers.has("cookie")).toBe(false);
      return Response.json({
        id,
        status: "succeeded",
        expires_at: new Date().toISOString(),
        result_url: "https://outside.example",
        private: "hidden",
      });
    }),
  );
  expect((await proxy(read(), "downloads", "../me")).status).toBe(404);
  expect(
    (
      await proxy(
        request("GET", { "sec-fetch-site": "cross-site" }),
        "downloads",
        id,
      )
    ).status,
  ).toBe(403);
  expect((await proxy(request("GET"), "background-jobs", id)).status).toBe(401);
  expect(fetch).not.toHaveBeenCalled();
  const result = await proxy(read(), "background-jobs", id);
  const body = await result.json();
  expect(body.result_url).toBe("/api/v1/downloads/" + id);
  expect(body.private).toBeUndefined();
  expect(result.headers.get("cache-control")).toBe("no-store");
  expect(
    (await proxy(read(), "background-jobs", crypto.randomUUID())).status,
  ).toBe(503);
});

it("restricts downloads to the v1 fields and handles expiry", async () => {
  const id = crypto.randomUUID();
  const read = () =>
    proxy(
      request("GET", { authorization: "Bearer synthetic" }),
      "downloads",
      id,
    );
  const now = new Date().toISOString();
  const fixture = {
    schema_version: 1,
    exported_at: now,
    account: {
      id,
      email: "test@example.com",
      role: "member",
      created_at: now,
      password_hash: "hidden",
    },
    settings: { theme: "dark", locale: "en-IN", revision: 2 },
    token: "hidden",
  };
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(Response.json(fixture))
      .mockResolvedValueOnce(Response.json({}, { status: 410 })),
  );
  const file = await read();
  expect(file.headers.get("content-disposition")).toBe(
    'attachment; filename="career-navigator-account.json"',
  );
  expect(file.headers.get("x-content-type-options")).toBe("nosniff");
  expect(await file.text()).not.toContain("hidden");
  const gone = await read();
  expect(gone.status).toBe(410);
  expect(gone.headers.has("content-disposition")).toBe(false);
});

it("requires a trusted origin for settings and preserves a safe conflict response", async () => {
  const body = JSON.stringify({ theme: "dark", revision: 1 });
  const patch = (source: string) =>
    new Request(origin + "/api/v1/me", {
      method: "PATCH",
      body,
      headers: {
        origin: source,
        host: "127.0.0.1:3210",
        authorization: "Bearer example",
        cookie: refresh,
        "content-length": String(body.length),
        "content-type": "application/json",
      },
    });
  vi.stubEnv("WEB_PORT", "3210");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (_url, init) => {
      expect(init.method).toBe("PATCH");
      expect(init.headers.get("authorization")).toBe("Bearer example");
      expect(init.headers.has("cookie")).toBe(false);
      expect(new TextDecoder().decode(init.body)).toBe(body);
      return Response.json({ error: "private" }, { status: 409 });
    }),
  );
  expect((await proxy(patch("https://foreign.example"), "me")).status).toBe(
    403,
  );
  expect(fetch).not.toHaveBeenCalled();
  const response = await proxy(patch(origin), "me");
  expect(response.status).toBe(409);
  expect((await response.json()).error.code).toBe("stale_settings");
});

it("rejects account data without a valid revision", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () =>
      Response.json({
        email: "member@example.com",
        id: "sample",
        settings: { theme: "dark", locale: "en" },
      }),
    ),
  );
  expect(
    (await proxy(request("GET", { authorization: "Bearer example" }), "me"))
      .status,
  ).toBe(503);
});

it("blocks cross-origin requests and missing CSRF headers before forwarding", async () => {
  vi.stubGlobal("fetch", vi.fn());
  expect(
    (await proxy(request("GET", { "sec-fetch-site": "cross-site" }), "csrf"))
      .status,
  ).toBe(403);
  expect(
    (await proxy(request("POST", { origin: "http://localhost:3210" }), "login"))
      .status,
  ).toBe(403);
  expect((await proxy(request("POST"), "refresh")).status).toBe(403);
  expect((await proxy(request("POST"), "logout")).status).toBe(403);
  expect((await proxy(request("GET"), "me")).status).toBe(401);
  expect(fetch).not.toHaveBeenCalled();
});

it("keeps the bearer route separate from the cookie and filters private data", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (_url, init) => {
      expect(init.headers.get("authorization")).toBe("Bearer example");
      expect(init.headers.has("cookie")).toBe(false);
      return Response.json({
        email: "member@example.com",
        id: "sample",
        revision: 1,
        password_hash: "private",
        settings: { theme: "system", locale: "en" },
      });
    }),
  );
  const result = await proxy(
    request("GET", { authorization: "Bearer example" }),
    "me",
  );
  expect(result.status).toBe(200);
  expect(await result.text()).not.toContain("private");
  expect(result.headers.get("cache-control")).toBe("no-store");
});

it("forwards only the refresh cookie and rejects malformed upstream cookie flags", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (_url, init) => {
      expect(init.headers.get("cookie")).toBe(refresh);
      expect(init.headers.has("authorization")).toBe(false);
      return Response.json(
        {
          access_token: "private",
          csrf_token: "a".repeat(64),
          expires_in: 600,
        },
        { headers: { "Set-Cookie": refresh } },
      );
    }),
  );
  const result = await proxy(
    request("POST", {
      "x-csrf-token": "a".repeat(64),
      authorization: "Bearer private",
    }),
    "refresh",
  );
  expect(result.status).toBe(503);
  expect(result.headers.has("set-cookie")).toBe(false);
  expect(await result.text()).not.toContain("private");
});
