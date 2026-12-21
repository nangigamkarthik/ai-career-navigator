// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import StatusPage from "../src/app/page";
import cases from "../../../packages/api-contracts/probes.json";
import { GET } from "../src/app/api/v1/health/[probe]/route";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function fakeApi(initial: keyof typeof cases) {
  const state = { mode: initial };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: Request) => {
      if (state.mode === "unreachable")
        throw new TypeError("transport failure");
      if (input.url.endsWith("/live")) return Response.json(cases.live);
      return Response.json(cases[state.mode], {
        status: state.mode === "ready" ? 200 : 503,
      });
    }),
  );
  return state;
}

it("shows loading, database outage and fresh retry", async () => {
  const state = fakeApi("databaseDown");
  render(<StatusPage />);
  screen.getByText("Checking systems");
  await screen.findByText("Database unavailable");
  screen.getByText("Skipped");
  state.mode = "ready";
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await screen.findByText("All systems operational");
  screen.getByText("Up to date");
  expect(fetch).toHaveBeenCalledTimes(4);
});

it("recognizes a stale schema", async () => {
  fakeApi("schemaBehind");
  render(<StatusPage />);
  await screen.findByText("Schema needs attention");
  screen.getByText("Connected");
});
it("distinguishes a transport failure from 503", async () => {
  fakeApi("unreachable");
  render(<StatusPage />);
  await screen.findByText("API unreachable");
  expect(screen.getAllByText("Unknown")).toHaveLength(2);
});

it("limits proxy paths and strips private fields", async () => {
  const proxy = (probe: string) =>
    GET(new Request("http://localhost/"), {
      params: Promise.resolve({ probe }),
    });
  vi.stubGlobal(
    "fetch",
    vi.fn(async () =>
      Response.json(
        { ...cases.databaseDown, secret: "do not forward" },
        { status: 503 },
      ),
    ),
  );
  expect((await proxy("private")).status).toBe(404);
  expect(fetch).not.toHaveBeenCalled();
  const result = await proxy("ready");
  expect(result.status).toBe(503);
  expect(await result.json()).toEqual(cases.databaseDown);
  expect(result.headers.get("cache-control")).toBe("no-store");
});

it("does not pass through a malformed success", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({ status: "ready" })),
  );
  const response = await GET(new Request("http://localhost/"), {
    params: Promise.resolve({ probe: "ready" }),
  });
  expect(response.status).toBe(502);
});
