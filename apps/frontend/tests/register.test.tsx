// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { POST } from "../src/app/api/v1/auth/register/route";
import RegistrationForm from "../src/app/register/form";
import fixture from "../../../packages/api-contracts/registration.json";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});
const origin = "http://127.0.0.1:3210";

function post(source = origin, contentType = "application/json", body = "{}") {
  vi.stubEnv("WEB_PORT", "3210");
  return POST(
    new Request(origin + "/api/v1/auth/register", {
      method: "POST",
      headers: {
        origin: source,
        host: "127.0.0.1:3210",
        "content-type": contentType,
        "content-length": String(body.length),
      },
      body,
    }),
  );
}

it("stops untrusted requests before contacting the backend", async () => {
  vi.stubGlobal("fetch", vi.fn());
  expect((await post("https://example.com")).status).toBe(403);
  expect((await post("http://localhost:3210")).status).toBe(403);
  expect((await post(origin, "text/plain")).status).toBe(415);
  expect(
    (await post(origin, "application/json", "a".repeat(4097))).status,
  ).toBe(413);
  expect(fetch).not.toHaveBeenCalled();
});

it("forwards only account fields and no cookies", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () =>
      Response.json(
        { ...fixture.created, password_hash: "private" },
        { status: 201, headers: { "set-cookie": "test=unexpected" } },
      ),
    ),
  );
  const response = await post();
  expect(response.status).toBe(201);
  expect(await response.json()).toEqual(fixture.created);
  expect(response.headers.has("set-cookie")).toBe(false);
  expect(response.headers.get("cache-control")).toBe("no-store");
});

it("uses safe error fields even on malformed or failed upstream responses", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(
        Response.json(
          {
            error: {
              message: "private",
              fields: [{ path: "email", input: "private" }],
            },
          },
          { status: 422 },
        ),
      )
      .mockRejectedValueOnce(new Error("private")),
  );
  const response = await post();
  expect(response.status).toBe(422);
  expect(await response.text()).not.toContain("private");
  expect((await post()).status).toBe(503);
});

it("keeps the form available after a conflict and clears it on success", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(
        Response.json(
          { error: { code: fixture.conflict.code } },
          { status: 409 },
        ),
      )
      .mockResolvedValueOnce(Response.json(fixture.created, { status: 201 })),
  );
  render(<RegistrationForm />);
  const email = screen.getByLabelText("Email address");
  fireEvent.change(email, { target: { value: "existing@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: crypto.randomUUID() },
  });
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  await screen.findByText(/email is unavailable/);
  fireEvent.change(email, { target: { value: fixture.created.email } });
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  await screen.findByText("Account created");
  expect(screen.queryByLabelText("Password")).toBeNull();
});
