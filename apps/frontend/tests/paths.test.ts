import { afterEach, expect, it, vi } from "vitest";
import { proxy } from "../src/app/api/v1/session-proxy";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});
it("allows private answer submissions only on a session's answers route", async () => {
  const send = vi.fn().mockResolvedValue(Response.json({ revision: 2 }));
  vi.stubGlobal("fetch", send);
  const path = crypto.randomUUID() + "/answers";
  expect((await proxy(request("GET"), "interviews", path)).status).toBe(404);
  expect((await proxy(request("POST", ""), "interviews", path)).status).toBe(
    401,
  );
  expect(
    (await proxy(request("POST"), "interviews", path + "/../me")).status,
  ).toBe(404);
  expect(send).not.toHaveBeenCalled();
  const res = await proxy(request("POST"), "interviews", path);
  expect(res.status).toBe(200);
  expect(res.headers.get("cache-control")).toBe("no-store");
  expect(send.mock.calls[0][0].pathname).toBe("/api/v1/interviews/" + path);
});
it("keeps assistant questions on the private POST route", async () => {
  const send = vi.fn();
  vi.stubGlobal("fetch", send);
  expect((await proxy(request("GET"), "assistant")).status).toBe(404);
  expect((await proxy(request("POST", ""), "assistant")).status).toBe(401);
  expect((await proxy(request("POST"), "assistant", "extra")).status).toBe(404);
  expect(send).not.toHaveBeenCalled();
});
it("restricts tracker paths, authentication and deletion preconditions", async () => {
  const send = vi.fn();
  vi.stubGlobal("fetch", send);
  const id = "cc140ed4-fc21-4873-8817-f08ae2e1f082";
  expect((await proxy(request("GET", ""), "applications")).status).toBe(401);
  expect((await proxy(request("PATCH"), "applications")).status).toBe(404);
  expect(
    (await proxy(request("GET"), "applications", id + "/events")).status,
  ).toBe(404);
  expect((await proxy(request("DELETE"), "applications", id)).status).toBe(422);
  expect(send).not.toHaveBeenCalled();
});
it("allows only authenticated reads of application version choices", async () => {
  const send = vi.fn();
  vi.stubGlobal("fetch", send);
  const path = "cc140ed4-fc21-4873-8817-f08ae2e1f082/versions";
  expect((await proxy(request("GET", ""), "applications", path)).status).toBe(
    401,
  );
  for (const method of ["PATCH", "POST", "DELETE"])
    expect((await proxy(request(method), "applications", path)).status).toBe(
      404,
    );
  expect(
    (await proxy(request("GET"), "applications", path + "/extra")).status,
  ).toBe(404);
  expect(send).not.toHaveBeenCalled();
});
const route = "career-recommendations";
const origin = "http://127.0.0.1:3210";
function request(method = "GET", token = "Bearer synthetic") {
  vi.stubEnv("WEB_PORT", "3210");
  return new Request(origin, {
    method,
    headers: {
      origin,
      host: "127.0.0.1:3210",
      "sec-fetch-site": "same-origin",
      authorization: token,
      "content-type": "application/json",
      "content-length": "2",
    },
    body: ["POST", "PATCH"].includes(method) ? "{}" : undefined,
  });
}
it("limits career comparisons to authenticated GET and POST on the fixed path", async () => {
  const send = vi.fn();
  vi.stubGlobal("fetch", send);
  expect((await proxy(request("GET", ""), route)).status).toBe(401);
  expect((await proxy(request("DELETE"), route)).status).toBe(404);
  expect((await proxy(request(), route, "../me")).status).toBe(404);
  expect(send).not.toHaveBeenCalled();
});
it("keeps private career results out of caches and hides upstream failures", async () => {
  const send = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({ paths: [], snapshot_id: null, number: null }),
    )
    .mockResolvedValueOnce(
      Response.json({ detail: "private sentinel" }, { status: 409 }),
    );
  vi.stubGlobal("fetch", send);
  const result = await proxy(request(), route);
  expect(result.status).toBe(200);
  expect(result.headers.get("cache-control")).toBe("no-store");
  const [url, options] = send.mock.calls[0];
  expect(url.pathname).toBe("/api/v1/" + route);
  expect(options.headers.get("authorization")).toBe("Bearer synthetic");
  const failure = await proxy(request("POST"), route);
  expect(failure.status).toBe(409);
  expect(await failure.text()).not.toContain("sentinel");
});
it("restricts plan task updates to the authenticated nested route", async () => {
  const send = vi.fn().mockResolvedValue(Response.json({ revision: 2 }));
  vi.stubGlobal("fetch", send);
  const path = crypto.randomUUID() + "/tasks/" + crypto.randomUUID();
  expect((await proxy(request("PATCH", ""), "roadmaps", path)).status).toBe(
    401,
  );
  expect((await proxy(request("GET"), "roadmaps", path)).status).toBe(404);
  expect(
    (await proxy(request("PATCH"), "roadmaps", path + "/../me")).status,
  ).toBe(404);
  expect(send).not.toHaveBeenCalled();
  const res = await proxy(request("PATCH"), "roadmaps", path);
  expect(res.status).toBe(200);
  expect(res.headers.get("cache-control")).toBe("no-store");
  expect(send.mock.calls[0][0].pathname).toBe("/api/v1/roadmaps/" + path);
});
