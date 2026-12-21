import createClient from "openapi-fetch";
import type { paths } from "../../../../packages/api-contracts/schema";

export type Health =
  "loading" | "ready" | "databaseDown" | "schemaBehind" | "offline" | "unknown";
export async function check(signal: AbortSignal): Promise<Health> {
  const api = createClient<paths>({
    baseUrl: window.location.origin,
    cache: "no-store",
    signal,
  });
  const [live, ready] = await Promise.allSettled([
    api.GET("/api/v1/health/live"),
    api.GET("/api/v1/health/ready"),
  ]);
  if (live.status !== "fulfilled" || live.value.data?.status !== "ok")
    return "offline";
  if (ready.status === "fulfilled") {
    const { response, data, error } = ready.value;
    if (
      response.status === 200 &&
      data?.status === "ready" &&
      data.checks.database === "ok" &&
      data.checks.schema === "ok"
    )
      return "ready";
    if (response.status === 503 && error?.status === "not_ready") {
      if (error.checks.database === "error") return "databaseDown";
      if (error.checks.schema === "error") return "schemaBehind";
    }
  }
  return "unknown";
}
