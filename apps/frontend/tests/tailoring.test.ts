import { afterEach, it, expect, vi } from "vitest";
import { proxy } from "../src/app/api/v1/session-proxy";
import { exportResponse } from "../src/app/api/v1/export-response";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});
const id = crypto.randomUUID();
it("requires a keyed export and accepts only PDF bytes from the private route", async () => {
  vi.stubEnv("WEB_PORT", "3210");
  const send = vi.fn();
  vi.stubGlobal("fetch", send);
  expect(
    (await proxy(request("POST"), "resume-versions", id + "/exports")).status,
  ).toBe(422);
  const download = () =>
    proxy(
      new Request(origin, {
        headers: {
          host: "127.0.0.1:3210",
          authorization: "Bearer synthetic",
          "sec-fetch-site": "same-origin",
        },
      }),
      "resume-exports",
      id,
    );
  const headers = {
    "content-type": "application/pdf",
    "content-disposition": "inline",
  };
  send.mockResolvedValueOnce(new Response("<html>", { headers }));
  expect((await download()).status).toBe(503);
  send.mockResolvedValueOnce(new Response("%PDF-1.4\n%%EOF", { headers }));
  const result = await download();
  expect(result.status).toBe(200);
  expect(result.headers.get("content-disposition")).toBe(
    'attachment; filename="resume.pdf"',
  );
  expect(result.headers.get("cache-control")).toBe("no-store");
  expect(result.headers.get("x-content-type-options")).toBe("nosniff");
});
it("rebuilds a PDF link only for the requested job", async () => {
  const path = "/api/v1/resume-exports/" + id;
  for (const result_url of [path, "https://example.org/" + id]) {
    const res = exportResponse("background-jobs", id, 200, {
      id,
      status: "succeeded",
      expires_at: new Date().toISOString(),
      result_url,
    });
    expect((await res?.json()).result_url).toBe(
      result_url === path ? path : "/api/v1/downloads/" + id,
    );
  }
});
const origin = "http://127.0.0.1:3210";
function request(method: string, key = "") {
  return new Request(origin, {
    method,
    body: "{}",
    headers: {
      origin,
      host: "127.0.0.1:3210",
      authorization: "Bearer synthetic",
      "content-type": "application/json",
      "content-length": "2",
      "idempotency-key": key,
    },
  });
}
it("allows only keyed submissions and scoped decision paths", async () => {
  vi.stubEnv("WEB_PORT", "3210");
  const send = vi
    .fn()
    .mockResolvedValue(
      Response.json(
        { id, expires_at: null, status: "queued" },
        { status: 202 },
      ),
    );
  vi.stubGlobal("fetch", send);
  expect((await proxy(request("POST"), "tailorings")).status).toBe(422);
  expect(
    (await proxy(request("PATCH"), "tailorings", id + "/changes/../me")).status,
  ).toBe(404);
  expect(send).not.toHaveBeenCalled();
  const result = await proxy(request("POST", id), "tailorings");
  expect(result.status).toBe(202);
  expect(result.headers.get("location")).toBe("/api/v1/background-jobs/" + id);
  expect(send.mock.calls[0][1].headers.get("idempotency-key")).toBe(id);
});
it("allows a tailoring result only for its own job", async () => {
  const path = "/api/v1/tailorings/" + id;
  const res = exportResponse("background-jobs", id, 200, {
    id,
    status: "succeeded",
    expires_at: null,
    result_url: path,
    secret: "test",
  });
  expect(await res?.json()).toEqual({
    id,
    status: "succeeded",
    expires_at: null,
    result_url: path,
  });
});
