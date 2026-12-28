import type { components } from "../../../../../../../../packages/api-contracts/schema";

const headers = { "Cache-Control": "no-store" };
const messages: Record<number, [string, string]> = {
  400: ["invalid_json", "Use valid JSON."],
  403: ["origin_denied", "Please use the local registration page."],
  409: ["registration_conflict", "This email is unavailable."],
  413: ["payload_too_large", "The registration details are too long."],
  415: ["unsupported_media_type", "Use JSON."],
  422: ["validation_failed", "Check your email address and password."],
  429: ["rate_limited", "Please try again in a minute."],
  503: [
    "registration_unavailable",
    "Registration is temporarily unavailable. Try again shortly.",
  ],
};

function failure(
  status: number,
  fields: components["schemas"]["FieldError"][] = [],
) {
  const [code, message] = messages[status];
  const body: components["schemas"]["Problem"] = {
    error: { code, message, fields, request_id: crypto.randomUUID() },
  };
  return Response.json(body, {
    status,
    headers: status === 429 ? { ...headers, "Retry-After": "60" } : headers,
  });
}

export async function POST(request: Request) {
  const origin = request.headers.get("origin");
  const port = process.env.WEB_PORT ?? "3210";
  if (
    !origin ||
    ![`http://127.0.0.1:${port}`, `http://localhost:${port}`].includes(
      origin,
    ) ||
    new URL(origin).host !== request.headers.get("host")
  )
    return failure(403);
  if (
    request.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !==
    "application/json"
  )
    return failure(415);
  const length = Number(request.headers.get("content-length"));
  if (!Number.isInteger(length) || length < 1 || length > 4096)
    return failure(413);
  try {
    const payload = await request.arrayBuffer();
    if (payload.byteLength !== length) return failure(400);
    const result = await fetch(
      new URL(
        "/api/v1/auth/register",
        process.env.INTERNAL_API_URL ?? "http://api:8000",
      ),
      {
        method: "POST",
        headers: { "content-type": "application/json", origin },
        body: payload,
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(10000),
      },
    );
    const body = await result.json();
    if (
      result.status === 201 &&
      typeof body?.id === "string" &&
      typeof body?.email === "string"
    ) {
      const account: components["schemas"]["Account"] = {
        id: body.id,
        email: body.email,
      };
      return Response.json(account, { status: 201, headers });
    }
    if (result.status in messages) {
      const fields = ["email", "password"]
        .filter((path) =>
          body.error?.fields?.some((f: { path: string }) => f.path === path),
        )
        .map((path) => ({ path, code: "invalid" }));
      return failure(result.status, fields);
    }
  } catch {
    // Keep credentials, driver errors and internal addresses out of browser responses.
  }
  return failure(503);
}
