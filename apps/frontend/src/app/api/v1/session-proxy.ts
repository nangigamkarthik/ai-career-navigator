import type { components } from "../../../../../../packages/api-contracts/schema";
import { exportResponse, uuid } from "./export-response";

const headers = { "Cache-Control": "no-store" };
const errors: Record<number, [string, string]> = {
  400: ["invalid_json", "Use valid JSON."],
  401: ["invalid_credentials", "Email or password is incorrect."],
  403: ["origin_denied", "Session check failed."],
  404: ["export_missing", "Export not found."],
  410: ["export_expired", "This export has expired."],
  500: ["internal_error", "Request failed."],
  409: ["stale_settings", "Settings changed. Load the latest version."],
  413: ["payload_too_large", "Request is too large."],
  415: ["unsupported_media_type", "Use JSON."],
  422: ["validation_failed", "Check the submitted details."],
  429: ["rate_limited", "Please try again in a minute."],
  503: ["auth_unavailable", "Sign-in is temporarily unavailable."],
};

function fail(status: number, login = false, exporting = false) {
  const [code, message] =
    status === 409 && exporting
      ? ["export_unavailable", "This export is unavailable."]
      : status === 401 && !login
        ? ["invalid_session", "Please sign in again."]
        : errors[status];
  const body: components["schemas"]["Problem"] = {
    error: { code, message, fields: [], request_id: crypto.randomUUID() },
  };
  return Response.json(body, {
    status,
    headers: status === 429 ? { ...headers, "Retry-After": "60" } : headers,
  });
}

export async function proxy(
  request: Request,
  op:
    | "profile"
    | "documents"
    | "jobs"
    | "search"
    | "assistant"
    | "career-recommendations"
    | "roadmaps"
    | "interviews"
    | "applications"
    | "matches"
    | "tailorings"
    | "resume-versions"
    | "resume-exports"
    | "skills"
    | "login"
    | "csrf"
    | "refresh"
    | "logout"
    | "me"
    | "export"
    | "background-jobs"
    | "downloads",
  id?: string,
) {
  const readExport = op === "background-jobs" || op === "downloads";
  const documents = op === "documents";
  const tailoring = op === "tailorings";
  const pdf = op === "resume-exports";
  const versions = op === "resume-versions";
  const matching =
    op === "jobs" ||
    op === "matches" ||
    tailoring ||
    pdf ||
    versions ||
    op === "career-recommendations" ||
    op === "roadmaps" ||
    op === "interviews" ||
    op === "applications" ||
    op === "search" ||
    op === "assistant";
  if (op === "interviews") {
    const parts = id?.split("/") ?? [];
    const allowed = !id
      ? ["GET", "POST"].includes(request.method)
      : uuid.test(parts[0]) &&
        ((parts.length === 1 && ["GET", "DELETE"].includes(request.method)) ||
          (parts.length === 2 &&
            parts[1] === "answers" &&
            request.method === "POST"));
    if (!allowed) return fail(404);
  } else if (op === "applications") {
    const parts = id?.split("/") ?? [];
    const allowed = !id
      ? ["GET", "POST"].includes(request.method)
      : uuid.test(parts[0]) &&
        ((parts.length === 1 &&
          ["GET", "PATCH", "DELETE"].includes(request.method)) ||
          (parts.length === 2 &&
            parts[1] === "versions" &&
            request.method === "GET"));
    if (!allowed) return fail(404);
  } else if (op === "roadmaps") {
    const parts = id?.split("/") ?? [];
    const allowed = !id
      ? ["GET", "POST"].includes(request.method)
      : uuid.test(parts[0]) &&
        ((parts.length === 1 && request.method === "GET") ||
          (parts.length === 3 &&
            parts[1] === "tasks" &&
            uuid.test(parts[2]) &&
            request.method === "PATCH"));
    if (!allowed) return fail(404);
  } else if (op === "career-recommendations") {
    if (id || !["GET", "POST"].includes(request.method)) return fail(404);
  } else if (op === "search" || op === "assistant") {
    if (id || request.method !== "POST") return fail(404);
  } else if (matching) {
    const parts = id?.split("/") ?? [];
    const valid = !id
      ? (!versions && !pdf && request.method === "POST") ||
        (op === "jobs" && request.method === "GET")
      : uuid.test(parts[0]) &&
        (parts.length === 1
          ? request.method === "GET" ||
            (op === "jobs" && request.method === "DELETE")
          : versions
            ? parts.length === 2 &&
              parts[1] === "exports" &&
              request.method === "POST"
            : tailoring
              ? (parts.length === 2 &&
                  parts[1] === "approve" &&
                  request.method === "POST") ||
                (parts.length === 3 &&
                  parts[1] === "changes" &&
                  uuid.test(parts[2]) &&
                  request.method === "PATCH")
              : op === "matches"
                ? parts.length === 2 &&
                  ["tailoring", "versions"].includes(parts[1]) &&
                  request.method === "GET"
                : parts.length === 2 &&
                  parts[1] === "revisions" &&
                  op === "jobs" &&
                  request.method === "POST");
    if (!valid) return fail(404);
  }
  const upload = documents && request.method === "POST";
  if (
    documents &&
    (id
      ? !uuid.test(id) || !["GET", "DELETE", "PATCH"].includes(request.method)
      : !["POST", "GET"].includes(request.method))
  )
    return fail(404);
  if (readExport && (!id || !uuid.test(id))) return fail(404);
  const exporting = readExport || op === "export";
  const profile = op === "profile" || op === "skills";
  let profilePath = "/api/v1/" + op;
  if (profile) {
    const [collection, key, ...extra] = (id ?? "").split("/");
    const valid = [
      "projects",
      "skills",
      "education",
      "experiences",
      "certifications",
      "achievements",
    ].includes(collection);
    const allowed =
      op === "skills"
        ? ["GET"]
        : !id
          ? ["GET", "PUT"]
          : collection === "confirm" && !key
            ? ["POST"]
            : valid
              ? key
                ? ["PATCH", "DELETE"]
                : ["GET", "POST"]
              : [];
    if (
      extra.length ||
      (key !== undefined && !uuid.test(key)) ||
      !allowed.includes(request.method)
    )
      return fail(404);
    if (id) profilePath += "/" + id;
    if (request.method === "GET") {
      const params = new URL(request.url).searchParams;
      const query = new URLSearchParams();
      for (const name of ["q", "cursor", "limit"])
        if (params.has(name)) query.set(name, params.get(name)!);
      if (query.size) profilePath += "?" + query.toString();
    }
  }
  const deleting = op === "me" && request.method === "DELETE";
  const host = request.headers.get("host");
  const port = process.env.WEB_PORT ?? "3210";
  const origin = "http://" + host;
  if (!["127.0.0.1:" + port, "localhost:" + port].includes(host ?? ""))
    return fail(403);
  const source = request.headers.get("origin");
  if (
    request.method !== "GET"
      ? source !== origin
      : request.headers.get("sec-fetch-site") !== "same-origin" ||
        (source !== null && source !== origin)
  )
    return fail(403);
  const upstream = new Headers({ origin });
  try {
    let body: ArrayBuffer | undefined;
    if (
      deleting ||
      (matching && request.method === "POST") ||
      (profile && ["POST", "PUT"].includes(request.method)) ||
      op === "login" ||
      op === "export" ||
      request.method === "PATCH"
    ) {
      if (
        request.headers
          .get("content-type")
          ?.split(";")[0]
          .trim()
          .toLowerCase() !== "application/json"
      )
        return fail(415);
      const length = Number(request.headers.get("content-length"));
      if (
        !Number.isInteger(length) ||
        length < 1 ||
        length > (documents || matching ? 400000 : profile ? 65536 : 4096)
      )
        return fail(413);
      body = await request.arrayBuffer();
      if (body.byteLength !== length) return fail(400);
      upstream.set("content-type", "application/json");
    }
    if (
      deleting ||
      ((documents || matching) && request.method === "DELETE") ||
      (profile &&
        (request.method === "DELETE" ||
          (request.method === "POST" && id !== "confirm")))
    ) {
      const revision = request.headers.get("if-match") ?? "";
      if (!/^"[1-9][0-9]{0,9}"$/.test(revision)) return fail(422);
      upstream.set("if-match", revision);
    }
    const submitDraft = tailoring && !id && request.method === "POST";
    const print = versions && request.method === "POST";
    if (op === "export" || upload || submitDraft || print) {
      const key = request.headers.get("idempotency-key") ?? "";
      if (!/^[ -~]{16,128}$/.test(key)) return fail(422);
      upstream.set("idempotency-key", key);
    }
    if (op === "me" || exporting || profile || documents || matching) {
      const token = request.headers.get("authorization") ?? "";
      if (!/^Bearer [A-Za-z0-9_.-]{1,2048}$/.test(token)) return fail(401);
      upstream.set("authorization", token);
    } else if (op !== "login") {
      const cookie = request.headers
        .get("cookie")
        ?.split(/;\s*/)
        .find((s) => /^navigator_refresh=[\w-]{43}$/.test(s));
      if (!cookie) return fail(401);
      upstream.set("cookie", cookie);
      if (op !== "csrf") {
        const csrf = request.headers.get("x-csrf-token") ?? "";
        if (!/^[a-f0-9]{64}$/.test(csrf)) return fail(403);
        upstream.set("x-csrf-token", csrf);
      }
    }
    if (upload) {
      const max = 5 * 1024 * 1024;
      const type = request.headers.get("content-type") ?? "";
      if (!/^multipart\/form-data;\s*boundary=/i.test(type)) return fail(415);
      const length = Number(request.headers.get("content-length"));
      if (!Number.isInteger(length) || length < 1 || length > max + 16384)
        return fail(413);
      body = await request.arrayBuffer();
      if (body.byteLength !== length) return fail(400);
      const form = await new Response(body, {
        headers: { "content-type": type },
      })
        .formData()
        .catch(() => null);
      const file = form?.get("file");
      if (
        !form ||
        Array.from(form.keys()).length !== 2 ||
        form.get("kind") !== "resume" ||
        !file ||
        typeof file === "string" ||
        !file.size
      )
        return fail(422);
      if (file.size > max || length - file.size > 16384) return fail(413);
      upstream.set("content-type", type);
    }
    const url = new URL(
      documents || matching
        ? "/api/v1/" + op + (id ? "/" + id : "")
        : profile
          ? profilePath
          : readExport
            ? "/api/v1/" + op + "/" + id
            : op === "export"
              ? "/api/v1/me/export"
              : op === "me"
                ? "/api/v1/me"
                : "/api/v1/auth/" + op,
      process.env.INTERNAL_API_URL ?? "http://api:8000",
    );
    const result = await fetch(url, {
      headers: upstream,
      method: request.method,
      body,
      redirect: "error",
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (pdf && result.ok) {
      if (
        result.headers.get("content-type") !== "application/pdf" ||
        Number(result.headers.get("content-length")) > 524288
      )
        return fail(503);
      const bytes = await result.arrayBuffer();
      if (
        bytes.byteLength > 524288 ||
        new TextDecoder().decode(bytes.slice(0, 5)) !== "%PDF-"
      )
        return fail(503);
      return new Response(bytes, {
        headers: {
          ...headers,
          "Content-Type": "application/pdf",
          "Content-Disposition": 'attachment; filename="resume.pdf"',
          "X-Content-Type-Options": "nosniff",
        },
      });
    }
    if ((submitDraft || print) && result.ok)
      return (
        exportResponse(
          print ? "export" : "tailorings",
          undefined,
          result.status,
          await result.json(),
        ) ?? fail(503)
      );
    if (documents && upload && result.ok)
      return (
        exportResponse(
          "documents",
          undefined,
          result.status,
          await result.json(),
        ) ?? fail(503)
      );
    if (profile || documents || matching) {
      if (!result.ok) {
        const status = result.status in errors ? result.status : 503;
        const code = (await result.json().catch(() => null))?.error?.code;
        const safe: Record<string, string> = {
          duplicate_skill: "This skill is already saved.",
          invalid_source: "Use an exact phrase from the posting.",
          invalid_skill: "Use a catalog skill or change its category.",
          invalid_term:
            "Exclude filler words and catalog skills from keywords.",
          empty_resume: "The selected file has no readable text.",
          input_missing: "This job or its evidence is no longer available.",
          stale_input: "An input changed. Reload and review it.",
          job_limit: "Remove a posting before adding another.",
          confirm_job: "Confirm the job first.",
          document_limit: "Remove a resume before uploading another.",
          invalid_document: "Choose a PDF or DOCX file.",
          stale_document:
            "This resume changed. Reopen it to see the latest draft.",
          invalid_corrections: "Check the corrected sections.",
          document_missing: "This resume is unavailable.",
          stale_profile: "Profile changed. Reload your profile.",
          fact_missing: "Entry unavailable.",
          planning_only: "Proposed projects stay in planning.",
          invalid_fact: "Check the entry and dates.",
          invalid_profile: "Check the profile details.",
          profile_full: "Your profile can hold up to 100 entries.",
        };
        if (typeof code === "string" && Object.hasOwn(safe, code))
          return Response.json(
            {
              error: {
                code,
                message: safe[code],
                fields: [],
                request_id: crypto.randomUUID(),
              },
            },
            { status, headers },
          );
        return fail(status);
      }
      if (result.status === 204 && request.method === "DELETE")
        return new Response(null, { status: 204, headers });
      const data = await result.json();
      const h = new Headers(headers);
      if (result.status === 201 && id !== "confirm" && uuid.test(data.id))
        h.set(
          "Location",
          (matching
            ? "/api/v1/" + (tailoring ? "resume-versions" : op)
            : profilePath) +
            "/" +
            data.id,
        );
      return Response.json(data, { status: result.status, headers: h });
    }
    if (!result.ok)
      return fail(
        result.status in errors ? result.status : 503,
        op === "login" || op === "export",
        exporting,
      );
    const h = new Headers(headers);
    if (deleting || op === "refresh" || op === "login" || op === "logout") {
      const cookie = result.headers.get("set-cookie") ?? "";
      if (
        !/^navigator_refresh=/.test(cookie) ||
        !/; HttpOnly/i.test(cookie) ||
        !/; SameSite=strict/i.test(cookie) ||
        !/; Path=\/api\/v1\/auth(?:;|$)/i.test(cookie) ||
        /;\s*domain=/i.test(cookie)
      )
        return fail(503);
      if (deleting && !/; Max-Age=0(?:;|$)/i.test(cookie)) return fail(503);
      h.set("set-cookie", cookie);
    }
    if (op === "logout")
      return result.status === 204
        ? new Response(null, { status: 204, headers: h })
        : fail(503);
    const data = await result.json();
    if (deleting) {
      if (result.status !== 202 || data.status !== "deleting") return fail(503);
      return Response.json({ status: "deleting" }, { status: 202, headers: h });
    }
    if (exporting)
      return exportResponse(op, id, result.status, data) ?? fail(503);
    if (op === "me") {
      if (
        typeof data.id !== "string" ||
        typeof data.email !== "string" ||
        !Number.isSafeInteger(data.revision) ||
        data.revision < 1 ||
        !["system", "light", "dark"].includes(data.settings?.theme) ||
        !["en", "en-IN", "en-GB", "en-US"].includes(data.settings?.locale)
      )
        return fail(503);
      return Response.json(
        {
          id: data.id,
          email: data.email,
          revision: data.revision,
          settings: {
            theme: data.settings.theme,
            locale: data.settings.locale,
          },
        },
        { headers: h },
      );
    }
    if (
      typeof data.csrf_token !== "string" ||
      !/^[a-f0-9]{64}$/.test(data.csrf_token)
    )
      return fail(503);
    if (op === "csrf")
      return Response.json({ csrf_token: data.csrf_token }, { headers: h });
    if (
      typeof data.access_token !== "string" ||
      !data.access_token ||
      !Number.isInteger(data.expires_in) ||
      data.expires_in < 1 ||
      data.expires_in > 600
    )
      return fail(503);
    const grant: components["schemas"]["Grant"] = {
      access_token: data.access_token,
      expires_in: data.expires_in,
      csrf_token: data.csrf_token,
    };
    return Response.json(grant, { headers: h });
  } catch {
    return fail(503);
  }
}
