"use client";

import { useEffect, useEffectEvent, useRef, useState } from "react";
import {
  ArrowLeft,
  FileText,
  FileUp,
  ShieldCheck,
  Trash2,
  Check,
  FolderOpen,
} from "lucide-react";
import createClient from "openapi-fetch";
import type {
  paths,
  components,
} from "../../../../../packages/api-contracts/schema";
import Landscape from "../landscape";

const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
type Resume = components["schemas"]["Document"];
type Item = components["schemas"]["Summary"];
const warnings = {
  no_text:
    "No readable text found. Scans need manual entry or a text-based file.",
  partial_scan:
    "Some pages have no text. Check the original for missing details.",
  duplicate_heading: "A heading appears more than once. Check both sections.",
  empty_section: "A heading has no text. Check whether anything is missing.",
  missing_headings:
    "No familiar headings found. Review the text as one section.",
};
const state = {
  queued: "Waiting",
  running: "Reading",
  succeeded: "Ready",
  failed: "Failed",
};
const label = (item: Item) =>
  item.format.toUpperCase() +
  " · " +
  new Date(item.created_at).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
  });
class Notice extends Error {}
function check(response: Response, code?: string) {
  if (response.ok) return;
  throw new Notice(
    code === "document_limit"
      ? "You have 10 resumes. Remove one to upload another."
      : response.status === 401
        ? "Your session ended. Sign in again."
        : response.status === 409
          ? "The resume changed. Reopen it to load the latest version."
          : response.status === 413
            ? "File or draft too large. Use a file up to 5 MiB."
            : response.status === 404
              ? "Resume unavailable. Reload your list."
              : response.status === 415
                ? "Choose a PDF or DOCX with the correct extension."
                : response.status === 422
                  ? "Check the file or corrected text. Keep edits under 60,000 characters."
                  : "Request failed. Please try again.",
  );
}

export default function Resumes({
  access,
  back,
  manual,
}: {
  access: () => string | undefined;
  back: () => void;
  manual: () => void;
}) {
  const [items, setItems] = useState<Item[]>([]);
  const [doc, setDoc] = useState<Resume>();
  const [draft, setDraft] = useState<string[]>([]);
  const [selection, setSelection] = useState<{ file: File; key: string }>();
  const [busy, setBusy] = useState(true);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [confirm, setConfirm] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const pending = doc && (doc.state === "queued" || doc.state === "running");
  const dirty = doc?.sections.some(
    (s, i) => draft[i] !== (s.correction ?? s.text),
  );
  const headers = () => ({ Authorization: "Bearer " + access() });

  function show(value?: Resume) {
    setDoc(value);
    setDraft(value?.sections.map((s) => s.correction ?? s.text) ?? []);
    setConfirm(false);
    if (value)
      setItems((old) =>
        old.map((item) => (item.id === value.id ? value : item)),
      );
  }
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await action();
    } catch (e) {
      setError(
        e instanceof Notice
          ? e.message
          : "Connection interrupted. Try again or reload the list.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function list() {
    const res = await api.GET("/api/v1/documents", { headers: headers() });
    check(res.response);
    setItems(res.data!);
  }
  const init = useEffectEvent(() => void run(list));
  useEffect(() => {
    const timer = window.setTimeout(() => init(), 0);
    return () => window.clearTimeout(timer);
  }, []);
  async function open(id: string) {
    const res = await api.GET("/api/v1/documents/{id}", {
      headers: headers(),
      params: { path: { id } },
    });
    check(res.response);
    show(res.data);
  }
  const poll = useEffectEvent(async (id: string) => {
    const res = await api.GET("/api/v1/background-jobs/{id}", {
      headers: headers(),
      params: { path: { id } },
    });
    check(res.response);
    return res.data!.status;
  });
  const finish = useEffectEvent((id: string) => void run(() => open(id)));
  useEffect(() => {
    if (!pending || !doc || error || confirm || busy) return;
    const id = doc.id;
    let active = true,
      attempts = 0;
    async function tick() {
      try {
        const status = await poll(id);
        if (!active) return;
        if (status === "failed" || status === "succeeded") finish(id);
        else if (++attempts >= 30)
          setError("Still processing. Check again later.");
        else timer = setTimeout(tick, 1000);
      } catch {
        if (active)
          setError("Status unavailable. Reopen this resume to try again.");
      }
    }
    let timer = setTimeout(tick, 1000);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [doc, pending, error, confirm, busy]);

  function choose(file?: File) {
    setNotice("");
    setError("");
    setSelection(undefined);
    if (!file) return;
    if (
      !/\.(pdf|docx)$/i.test(file.name) ||
      !file.size ||
      file.size > 5242880
    ) {
      setError("Choose a nonempty PDF or DOCX up to 5 MiB.");
      return;
    }
    setSelection({ file, key: crypto.randomUUID() });
  }
  async function upload() {
    if (!selection) return;
    const { file, key } = selection;
    const res = await api.POST("/api/v1/documents", {
      headers: headers(),
      params: { header: { "Idempotency-Key": key } },
      body: { kind: "resume", file: file.name },
      bodySerializer: ({ kind }) => {
        const form = new FormData();
        form.append("kind", kind);
        form.append("file", file);
        return form;
      },
    });
    check(res.response, res.error?.error.code);
    await list();
    await open(res.data!.id);
    setSelection(undefined);
  }
  async function save() {
    if (!doc) return;
    const corrections = doc.sections.map((s, i) =>
      s.text === draft[i] ? null : draft[i],
    );
    const res = await api.PATCH("/api/v1/documents/{id}", {
      headers: headers(),
      params: { path: { id: doc.id } },
      body: { revision: doc.revision, corrections },
    });
    check(res.response);
    show(res.data);
    setNotice("Draft saved. The original is unchanged.");
  }
  async function remove() {
    if (!doc) return;
    const res = await api.DELETE("/api/v1/documents/{id}", {
      headers: headers(),
      params: {
        path: { id: doc.id },
        header: { "If-Match": '"' + doc.revision + '"' },
      },
    });
    check(res.response);
    show();
    setItems((old) => old.filter((i) => i.id !== doc.id));
    setNotice("Resume removed.");
  }
  function leave(action: () => void) {
    if (dirty && !window.confirm("Discard unsaved corrections?")) return;
    setError("");
    setNotice("");
    action();
  }
  return (
    <main className="wrap career resumes">
      <button
        disabled={busy}
        className="career-back"
        onClick={() => leave(back)}
      >
        <ArrowLeft size={16} />
        Account settings
      </button>
      <div className="profile-banner">
        <Landscape />
        <div className="profile-info">
          <div className="account-badge">
            <ShieldCheck size={16} />
            Private · Processed locally
          </div>
          <h1>Resumes</h1>
          <p>Review imported text before using it in your profile.</p>
        </div>
      </div>
      <div className="career-layout">
        <nav aria-label="Resume library">
          <button
            aria-current={!doc ? "page" : undefined}
            disabled={busy}
            onClick={() =>
              leave(() => {
                show();
                void run(list);
              })
            }
          >
            <FileUp size={17} />
            Upload
          </button>
          <div className="library-count">Saved files · {items.length}/10</div>
          {items.map((item) => (
            <button
              key={item.id}
              disabled={busy}
              aria-current={doc?.id === item.id ? "page" : undefined}
              onClick={() => leave(() => void run(() => open(item.id)))}
            >
              <FileText size={17} />
              <span>
                {label(item)}
                <small>{state[item.state]}</small>
              </span>
            </button>
          ))}
          <button disabled={busy} onClick={() => leave(manual)}>
            <FolderOpen size={17} />
            Enter manually
          </button>
        </nav>
        <section className="career-panel" aria-busy={busy}>
          {error && (
            <div className="career-notice career-error" role="alert">
              {error}
            </div>
          )}
          {notice && (
            <div className="career-notice" role="status">
              <Check size={16} />
              {notice}
            </div>
          )}
          {!doc ? (
            <>
              <h2>Upload a resume</h2>
              <p>
                Choose a text PDF or DOCX. Use a copy without active links,
                macros or passwords.
              </p>
              <div
                className="career-empty drop"
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  if (!busy) choose(e.dataTransfer.files[0]);
                }}
              >
                <FileUp size={34} />
                <h3>{selection?.file.name ?? "Drop a file here"}</h3>
                <p>PDF or DOCX · 5 MiB maximum</p>
                <input
                  hidden
                  ref={input}
                  aria-label="Resume file"
                  type="file"
                  accept=".pdf,.docx"
                  onChange={(e) => {
                    choose(e.target.files?.[0]);
                    e.target.value = "";
                  }}
                />
                <div className="career-actions">
                  <button
                    disabled={busy}
                    className={selection ? "" : "primary"}
                    onClick={() => input.current?.click()}
                  >
                    {selection ? "Change file" : "Choose file"}
                  </button>
                  {selection && (
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() => void run(upload)}
                    >
                      {busy ? "Uploading…" : "Upload and review"}
                    </button>
                  )}
                </div>
              </div>
              <p className="retention">
                Your original file and draft stay on this installation until you
                remove the resume or delete your account.
              </p>
            </>
          ) : (
            <>
              <div className="career-heading">
                <h2>
                  {pending
                    ? "Reading resume…"
                    : doc.state === "failed"
                      ? "Unable to read file"
                      : "Review sections"}
                </h2>
                <span className="review-number">{label(doc)}</span>
              </div>
              {pending && (
                <p role="status">
                  You can leave this page and reopen the file later.
                </p>
              )}
              {doc.state === "failed" && (
                <p role="alert">
                  {doc.error_code === "invalid_document"
                    ? "The file is damaged, protected or unsupported. Try a plain text PDF or DOCX."
                    : "Processing stopped after retries. Try uploading again later."}{" "}
                  The file contents have been removed.
                </p>
              )}
              {doc.warnings.map((w) => (
                <p key={w} className="career-notice">
                  {warnings[w]}
                </p>
              ))}
              {doc.sections.length > 0 && (
                <>
                  <p>
                    Fix any mistakes below. Saving a draft leaves your career
                    profile unchanged.
                  </p>
                  <div className="career-fields">
                    {doc.sections.map((s, i) => (
                      <div key={i} className="wide">
                        <label>
                          {s.heading}
                          <textarea
                            aria-label={s.heading}
                            rows={Math.min(
                              10,
                              Math.max(2, draft[i].split("\n").length + 1),
                            )}
                            disabled={busy || confirm}
                            value={draft[i]}
                            onChange={(e) => {
                              setDraft(
                                draft.map((v, j) =>
                                  i === j ? e.target.value : v,
                                ),
                              );
                              setNotice("");
                            }}
                          />
                        </label>
                        <details>
                          <summary>
                            Original text · {s.span[1] - s.span[0]} characters
                          </summary>
                          <p>{s.text || "Empty section"}</p>
                        </details>
                      </div>
                    ))}
                  </div>
                </>
              )}
              <div className="career-actions">
                {confirm ? (
                  <>
                    <strong>
                      Remove this file, draft and dependent resume versions
                      permanently? Application history stays, but links to these
                      versions are cleared.
                    </strong>
                    <button disabled={busy} onClick={() => setConfirm(false)}>
                      Cancel
                    </button>
                    <button
                      className="danger"
                      disabled={busy}
                      onClick={() => void run(remove)}
                    >
                      Remove permanently
                    </button>
                  </>
                ) : (
                  <>
                    <button disabled={busy} onClick={() => setConfirm(true)}>
                      <Trash2 size={15} />
                      Remove resume
                    </button>
                    {error && (
                      <button
                        disabled={busy}
                        onClick={() =>
                          leave(() => void run(() => open(doc.id)))
                        }
                      >
                        Reload resume
                      </button>
                    )}
                    {doc.sections.length > 0 && (
                      <button
                        disabled={!dirty || busy}
                        className="primary"
                        onClick={() => void run(save)}
                      >
                        Save corrections
                      </button>
                    )}
                  </>
                )}
              </div>
            </>
          )}
        </section>
      </div>
    </main>
  );
}
