"use client";
import { useState, useRef, useEffectEvent, useEffect } from "react";
import { FilePenLine, Check, X } from "lucide-react";
import createClient from "openapi-fetch";
import type {
  components,
  paths,
} from "../../../../../packages/api-contracts/schema";
type Schema = components["schemas"];
const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
class Notice extends Error {}
function read<T>(r: { data?: T; response: Response }): T {
  const status = r.response.status;
  if (!r.response.ok)
    throw new Notice(
      status === 409
        ? "The draft or its evidence changed. Reopen the comparison or create a new comparison."
        : status === 429
          ? "Please wait a minute before trying again."
          : status === 401
            ? "Sign in again."
            : status === 404
              ? "This source is unavailable."
              : "Could not load the suggestions. Try again.",
    );
  return r.data!;
}

export default function Tailoring({
  match,
  access,
}: {
  match: Schema["Match"];
  access: () => string | undefined;
}) {
  const [draft, setDraft] = useState<Schema["ChangeSet"]>();
  const [versions, setVersions] = useState<Schema["Version"][]>([]);
  const [selected, setSelected] = useState(0);
  const version = versions[selected];
  const reviewing = draft?.state === "review";
  const ready = draft?.changes.every((c) => c.decision !== "pending");
  const nonempty = draft?.changes.some(
    (c) => c.decision === "accept" || c.original,
  );
  const [mode, setMode] = useState(false);
  const [busy, setBusy] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const key = useRef("");
  const headers = () => ({ Authorization: "Bearer " + access() });
  const active = useRef(false);
  async function run(task: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    setError("");
    try {
      await task();
    } catch (e) {
      setError(
        e instanceof Notice
          ? e.message
          : "Connection interrupted. Reopen the draft to check its status.",
      );
    } finally {
      setBusy(false);
      setMessage("");
    }
  }
  async function follow(ref: Schema["JobRef"]) {
    setMessage("Preparing suggestions…");
    for (let n = 0; ref.status !== "succeeded" && n < 25; n++) {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      if (!active.current) return;
      ref = read(
        await api.GET("/api/v1/background-jobs/{id}", {
          headers: headers(),
          params: { path: { id: ref.id } },
        }),
      );
    }
    if (ref.status !== "succeeded")
      throw new Notice("Still processing. Check again shortly.");
    const data = read(
      await api.GET("/api/v1/tailorings/{id}", {
        headers: headers(),
        params: { path: { id: ref.id } },
      }),
    );
    setDraft(data);
    key.current = "";
  }
  async function restore() {
    setVersions(
      read(
        await api.GET("/api/v1/matches/{id}/versions", {
          headers: headers(),
          params: { path: { id: match.id } },
        }),
      ),
    );
    setSelected(0);
    const res = await api.GET("/api/v1/matches/{id}/tailoring", {
      headers: headers(),
      params: { path: { id: match.id } },
    });
    if (res.response.status !== 404) await follow(read(res));
  }
  const init = useEffectEvent(() => void run(restore));
  async function approve() {
    if (!draft) return;
    const saved = read(
      await api.POST("/api/v1/tailorings/{id}/approve", {
        headers: headers(),
        params: { path: { id: draft.id } },
        body: { revision: draft.revision },
      }),
    );
    setVersions([saved, ...versions]);
    setSelected(0);
    setDraft({ ...draft, state: "approved" });
  }
  async function download() {
    setMessage("Preparing your PDF…");
    let job = read(
      await api.POST("/api/v1/resume-versions/{id}/exports", {
        headers: headers(),
        params: {
          path: { id: version.id },
          header: { "Idempotency-Key": crypto.randomUUID() },
        },
        body: { format: "pdf", template: "classic" },
      }),
    );
    for (let i = 0; i < 35 && ["queued", "running"].includes(job.status); i++) {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      if (!active.current) return;
      job = read(
        await api.GET("/api/v1/background-jobs/{id}", {
          headers: headers(),
          params: { path: { id: job.id } },
        }),
      );
    }
    if (job.status !== "succeeded")
      throw new Notice(
        "PDF unavailable. Classic supports Latin text. Check for unsupported characters or try again.",
      );
    const blob = read(
      await api.GET("/api/v1/resume-exports/{id}", {
        headers: headers(),
        params: { path: { id: job.id } },
        parseAs: "blob",
      }),
    );
    if (!active.current) return;
    const link = document.createElement("a");
    const url = URL.createObjectURL(blob);
    link.href = url;
    link.download = "resume-v" + version.number + ".pdf";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  useEffect(() => {
    active.current = true;
    const timer = setTimeout(() => init(), 0);
    return () => {
      active.current = false;
      clearTimeout(timer);
    };
  }, []);
  async function generate() {
    if (!key.current) key.current = crypto.randomUUID();
    const ref = read(
      await api.POST("/api/v1/tailorings", {
        headers: headers(),
        params: { header: { "Idempotency-Key": key.current } },
        body: {
          match_id: match.id,
          template: "classic",
          mode: mode ? "local" : "rules",
        },
      }),
    );
    await follow(ref);
  }
  async function decide(id: string, decision: "accept" | "reject") {
    if (!draft) return;
    const data = read(
      await api.PATCH("/api/v1/tailorings/{id}/changes/{change_id}", {
        headers: headers(),
        params: { path: { id: draft.id, change_id: id } },
        body: { revision: draft.revision, decision },
      }),
    );
    setDraft(data);
  }
  return (
    <section className="tailoring" aria-label="Resume suggestions">
      <div className="career-heading">
        <h2>Tailor your resume</h2>
        {draft && reviewing && (
          <span className="review-number">Review · v{draft.revision}</span>
        )}
      </div>
      <p>
        Draft from selected profile facts. Your uploaded file and profile stay
        unchanged.
      </p>
      {draft && reviewing ? (
        <>
          <p role="status">
            {draft.used === "local"
              ? "Local model ranking"
              : "Rule-based draft"}{" "}
            · {draft.changes.filter((c) => c.decision !== "pending").length} of{" "}
            {draft.changes.length} reviewed
          </p>
          {draft.warning && (
            <p className="job-warning">
              {draft.warning} Using the local rules.
            </p>
          )}
          {draft.changes.map((c, i) => (
            <article className="job-finding" key={c.id}>
              <div className="career-heading">
                <strong>
                  {c.path === "summary" ? "Skills summary" : "Entry " + (i + 1)}
                </strong>
                <span data-status={c.decision}>{c.decision}</span>
              </div>
              <small>Original</small>
              <p>{c.original || "No summary in the selected facts."}</p>
              <small>Suggested</small>
              <p className="proposal-text">{c.proposed}</p>
              <details>
                <summary>Why this edit?</summary>
                <p>{c.reason}</p>
                <p>
                  Profile review {match.snapshot_number} ·{" "}
                  {c.fact_ids.map((id) => "Fact " + id.slice(0, 8)).join(", ")}
                </p>
              </details>
              <div className="career-actions">
                <button
                  disabled={busy}
                  aria-pressed={c.decision === "reject"}
                  onClick={() => void run(() => decide(c.id, "reject"))}
                >
                  <X size={16} />
                  Reject
                </button>
                <button
                  disabled={busy}
                  aria-pressed={c.decision === "accept"}
                  onClick={() => void run(() => decide(c.id, "accept"))}
                >
                  <Check size={16} />
                  Accept
                </button>
              </div>
            </article>
          ))}
          <p>
            Decisions are saved for review. Rejected edits keep the original
            wording.
          </p>
          {ready && !nonempty && (
            <p>
              There is no original summary. Accept the summary or compare more
              entries to create a resume.
            </p>
          )}
          <button
            className="primary"
            disabled={busy || !ready || !nonempty}
            onClick={() => void run(approve)}
          >
            Approve and save version
          </button>
          <small>
            Approval locks these decisions and includes your profile display
            name. Only the selected entries shown here are included.
          </small>
        </>
      ) : (
        <>
          <label className="local-ranking">
            <input
              type="checkbox"
              disabled={busy}
              checked={mode}
              onChange={(e) => {
                key.current = "";
                setMode(e.target.checked);
              }}
            />
            Use local AI to order skills if available
          </label>
          <small>
            Only skill names and job priorities go to the configured local
            model. Rules work offline.
          </small>
          <button
            className="primary"
            disabled={busy}
            onClick={() => void run(generate)}
          >
            <FilePenLine size={16} />
            {version ? "Create another draft" : "Create suggestions"}
          </button>
        </>
      )}
      {version && (
        <section aria-label="Approved resume" className="saved-resume">
          <div className="career-heading">
            <h3>Approved resume</h3>
            <select
              aria-label="Saved version"
              disabled={busy}
              value={selected}
              onChange={(e) => setSelected(Number(e.target.value))}
            >
              {versions.map((v, i) => (
                <option key={v.id} value={i}>
                  Version {v.number} ·{" "}
                  {new Date(v.created_at).toLocaleDateString()}
                </option>
              ))}
            </select>
          </div>
          <article className="classic-preview">
            <h3>{version.name || "Resume"}</h3>
            {version.sections.map((section, i) => (
              <div key={i}>
                {section.heading !== version.sections[i - 1]?.heading && (
                  <h4>{section.heading}</h4>
                )}
                <p>{section.text}</p>
              </div>
            ))}
          </article>
          <small>
            Classic · Text preview. Deleting the linked source removes its saved
            versions. Download a copy to keep it.
          </small>
          <button
            className="primary"
            disabled={busy}
            onClick={() => void run(download)}
          >
            Download PDF
          </button>
        </section>
      )}
      {message && <p role="status">{message}</p>}
      {error && (
        <div className="career-error" role="alert">
          {error}
          <button disabled={busy} onClick={() => void run(restore)}>
            Check again
          </button>
        </div>
      )}
    </section>
  );
}
