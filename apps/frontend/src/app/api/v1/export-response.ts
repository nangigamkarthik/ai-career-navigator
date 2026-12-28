import type { components } from "../../../../../../packages/api-contracts/schema";

export const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const date = (s: unknown) =>
  typeof s === "string" && Number.isFinite(Date.parse(s));
const headers = { "Cache-Control": "no-store" };

// Reconstruct both shapes. Never forward an upstream URL, arbitrary fields or filename.
export function exportResponse(
  op: "export" | "documents" | "tailorings" | "background-jobs" | "downloads",
  id: string | undefined,
  status: number,
  data: Record<string, unknown>,
) {
  const submit = op === "export" || op === "documents" || op === "tailorings";
  if (status !== (submit ? 202 : 200)) return;
  if (op === "downloads") {
    const { account, settings, exported_at } =
      data as unknown as components["schemas"]["Archive"];
    if (
      data.schema_version !== 1 ||
      !date(exported_at) ||
      !account ||
      !settings ||
      !uuid.test(account.id) ||
      typeof account.email !== "string" ||
      !date(account.created_at) ||
      !["member", "curator", "evaluator"].includes(account.role) ||
      !["light", "dark", "system"].includes(settings.theme) ||
      !["en", "en-IN", "en-GB", "en-US"].includes(settings.locale) ||
      !Number.isSafeInteger(settings.revision) ||
      settings.revision < 1
    )
      return;
    const archive: components["schemas"]["Archive"] = {
      schema_version: 1,
      exported_at,
      account: {
        id: account.id,
        email: account.email,
        role: account.role,
        created_at: account.created_at,
      },
      settings: {
        theme: settings.theme,
        locale: settings.locale,
        revision: settings.revision,
      },
    };
    return Response.json(archive, {
      headers: {
        ...headers,
        "X-Content-Type-Options": "nosniff",
        "Content-Disposition":
          'attachment; filename="career-navigator-account.json"',
      },
    });
  }
  const job = data as unknown as components["schemas"]["JobRef"];
  const documentJob = job.expires_at === null && op !== "export";
  if (
    typeof job.id !== "string" ||
    !uuid.test(job.id) ||
    (id && job.id !== id) ||
    (!documentJob && !date(job.expires_at)) ||
    (op === "documents" && !documentJob) ||
    (documentJob && ["expired", "cancelled"].includes(job.status)) ||
    ![
      "queued",
      "running",
      "succeeded",
      "failed",
      "cancelled",
      "expired",
    ].includes(job.status)
  )
    return;
  const clean: components["schemas"]["JobRef"] = {
    id: job.id,
    status: job.status,
    expires_at: job.expires_at,
  };
  if (job.status === "succeeded")
    clean.result_url =
      (documentJob
        ? job.result_url === "/api/v1/tailorings/" + job.id
          ? "/api/v1/tailorings/"
          : "/api/v1/documents/"
        : job.result_url === "/api/v1/resume-exports/" + job.id
          ? "/api/v1/resume-exports/"
          : "/api/v1/downloads/") + job.id;
  else if (job.status === "queued" || job.status === "running")
    clean.retry_after_seconds = 1;
  else if (documentJob)
    clean.error_code =
      job.error_code === "invalid_document"
        ? "invalid_document"
        : "parser_unavailable";
  else clean.error_code = `export_${job.status}`;
  return Response.json(clean, {
    status,
    headers: submit
      ? { ...headers, Location: "/api/v1/background-jobs/" + job.id }
      : headers,
  });
}
