// @vitest-environment node
import { afterEach, expect, it, vi } from "vitest";
import { proxy } from "../src/app/api/v1/session-proxy";

const host = "127.0.0.1:3210",
  origin = "http://" + host;
const id = crypto.randomUUID();
const headers = {
  host,
  origin,
  "sec-fetch-site": "same-origin",
  authorization: "Bearer synthetic",
  "idempotency-key": crypto.randomUUID(),
};
afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

async function upload(size: number, extra = false) {
  vi.stubEnv("WEB_PORT", "3210");
  const form = new FormData();
  form.append("kind", "resume");
  form.append("file", new Blob([new Uint8Array(size)]), "sample.pdf");
  if (extra) form.append("owner", "forged");
  const req = new Request(origin, { method: "POST", headers, body: form });
  req.headers.set(
    "content-length",
    String((await req.clone().arrayBuffer()).byteLength),
  );
  return proxy(req, "documents");
}

it("checks actual multipart file size and unexpected fields before forwarding", async () => {
  const send = vi
    .fn()
    .mockResolvedValue(
      Response.json(
        { id, status: "queued", expires_at: null },
        { status: 202 },
      ),
    );
  vi.stubGlobal("fetch", send);
  expect((await upload(5242881)).status).toBe(413);
  expect((await upload(5, true)).status).toBe(422);
  expect(send).not.toHaveBeenCalled();
  const res = await upload(5242880);
  expect(res.status).toBe(202);
  expect(res.headers.get("location")).toBe("/api/v1/background-jobs/" + id);
  const forwarded = send.mock.calls[0][1].headers;
  expect(forwarded.get("cookie")).toBeNull();
  expect(forwarded.get("idempotency-key")).toBe(headers["idempotency-key"]);
});
it("allows only document IDs and conditional deletion", async () => {
  vi.stubEnv("WEB_PORT", "3210");
  const send = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", send);
  const req = new Request(origin, { method: "DELETE", headers });
  expect((await proxy(req, "documents", "../me")).status).toBe(404);
  expect((await proxy(req, "documents", id)).status).toBe(422);
  expect(send).not.toHaveBeenCalled();
  req.headers.set("if-match", '"2"');
  expect((await proxy(req, "documents", id)).status).toBe(204);
});
it("reconstructs document status with a local path, never the upstream URL", async () => {
  vi.stubEnv("WEB_PORT", "3210");
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      Response.json({
        id,
        status: "succeeded",
        expires_at: null,
        result_url: "https://outside.example",
        content: "private",
      }),
    ),
  );
  const res = await proxy(
    new Request(origin, { headers }),
    "background-jobs",
    id,
  );
  expect(await res.json()).toEqual({
    id,
    status: "succeeded",
    expires_at: null,
    result_url: "/api/v1/documents/" + id,
  });
});
