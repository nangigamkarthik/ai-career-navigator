import type { components } from "../../../../../../../../packages/api-contracts/schema";

type Probe = components["schemas"]["Probe"];
const headers = { "Cache-Control": "no-store" };

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ probe: string }> },
) {
  const { probe } = await params;
  if (probe !== "live" && probe !== "ready")
    return new Response(null, { status: 404 });
  try {
    const url = new URL(
      "/api/v1/health/" + probe,
      process.env.INTERNAL_API_URL ?? "http://api:8000",
    );
    const result = await fetch(url, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(2500),
    });
    const body = await result.json();
    if (probe === "live" && result.status === 200 && body?.status === "ok")
      return Response.json({ status: "ok" }, { headers });
    if (probe === "ready") {
      const { database, schema } = body?.checks ?? {};
      const success =
        result.status === 200 &&
        body?.status === "ready" &&
        database === "ok" &&
        schema === "ok";
      const failed =
        result.status === 503 &&
        body?.status === "not_ready" &&
        ((database === "error" && schema === "skipped") ||
          (database === "ok" && schema === "error"));
      if (success || failed) {
        const safe: Probe = {
          status: success ? "ready" : "not_ready",
          checks: { database, schema },
        };
        return Response.json(safe, { status: result.status, headers });
      }
    }
  } catch {
    // Connection failures and invalid upstream responses share a safe public error.
  }
  return Response.json({ status: "unreachable" }, { status: 502, headers });
}
