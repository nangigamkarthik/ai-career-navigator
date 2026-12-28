"use client";

import { useEffect, useState, useRef, type FormEvent } from "react";
import { ChevronDown, FileDown } from "lucide-react";
import createClient from "openapi-fetch";
import type {
  components,
  paths,
} from "../../../../../packages/api-contracts/schema";

type Job = components["schemas"]["JobRef"];
const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
const expired = "This export expired. Request a new copy.";
const session = "Your session may have ended. Reload to check it.";

export default function AccountExport({
  access,
  disabled,
}: {
  access: () => string | undefined;
  disabled: boolean;
}) {
  const [job, setJob] = useState<Job | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const key = useRef<string | null>(null);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);

  function reset() {
    setJob(null);
    setError("");
    setSaved(false);
    key.current = null;
  }

  async function run(
    action: "submit" | "poll" | "download",
    password?: string,
  ) {
    if (disabled || active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    setError("");
    setSaved(false);
    const auth = () => ({
      headers: { Authorization: "Bearer " + access() },
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
    });
    try {
      let ref = job;
      if (action === "download" && ref) {
        const result = await api.GET("/api/v1/downloads/{id}", {
          ...auth(),
          params: { path: { id: ref.id } },
          parseAs: "blob",
        });
        if (!result.data) {
          if ([404, 410].includes(result.response.status)) {
            reset();
            setError(expired);
          } else
            setError(
              result.response.status === 401
                ? session
                : "Download failed. Try again.",
            );
          return;
        }
        if (controller.signal.aborted || !access()) return;
        const url = URL.createObjectURL(result.data);
        const link = document.createElement("a");
        link.href = url;
        link.download = "career-navigator-account.json";
        link.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        setSaved(true);
        return;
      }
      if (action === "submit" && password) {
        key.current ??= crypto.randomUUID();
        const result = await api.POST("/api/v1/me/export", {
          ...auth(),
          params: { header: { "Idempotency-Key": key.current } },
          body: { password },
        });
        if (!result.data) {
          const code = result.response.status;
          if (code === 409) key.current = null;
          setError(
            code === 401
              ? "Check your password and sign-in session."
              : code === 429
                ? "Too many attempts. Try again in a minute."
                : "Couldn’t start your export. Enter your password and try again.",
          );
          return;
        }
        ref = result.data;
        key.current = null;
      }
      for (let attempt = 0; ref && !controller.signal.aborted; attempt++) {
        if (
          ref.status === "failed" ||
          ref.status === "cancelled" ||
          ref.status === "expired"
        ) {
          reset();
          setError(
            ref.status === "expired"
              ? expired
              : ref.status === "cancelled"
                ? "Your settings or session changed. Request a new copy."
                : "Export failed. Request a new copy.",
          );
          return;
        }
        setJob(ref);
        if (ref.status === "succeeded" || attempt >= 30) return;
        await new Promise((resolve) => window.setTimeout(resolve, 1000));
        if (controller.signal.aborted) return;
        const next = await api.GET("/api/v1/background-jobs/{id}", {
          ...auth(),
          params: { path: { id: ref.id } },
        });
        if (!next.data) {
          if (next.response.status === 404) {
            reset();
            setError("This export is unavailable. Request a new copy.");
          } else
            setError(
              next.response.status === 401
                ? session
                : "Couldn’t check progress. Try again.",
            );
          return;
        }
        ref = next.data;
      }
    } catch {
      setError("Connection interrupted. Try again.");
    } finally {
      active.current = null;
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const field = event.currentTarget.elements.namedItem(
      "export-password",
    ) as HTMLInputElement;
    const value = field.value;
    field.value = "";
    void run("submit", value);
  }
  const ready = job?.status === "succeeded";
  return (
    <details className="account-export">
      <summary>
        <FileDown size={42} aria-hidden />
        <span>
          Export account data
          <small>Account details and saved preferences</small>
        </span>
        <ChevronDown size={18} aria-hidden />
      </summary>
      <form method="post" onSubmit={submit}>
        <p>
          Your JSON file includes your email, account ID, role, join date and
          saved settings. Keep it private. Download it here within one hour of
          requesting it.
        </p>
        {error && <p role="alert">{error}</p>}
        <div role="status">
          {(job || busy) && (
            <p className="export-note">
              {ready
                ? saved
                  ? "Download started."
                  : busy
                    ? "Downloading…"
                    : "Ready to download until " +
                      new Date(job.expires_at!).toLocaleTimeString([], {
                        hour: "numeric",
                        minute: "2-digit",
                      }) +
                      "."
                : job
                  ? busy
                    ? "Preparing your file…"
                    : "Still preparing your file. Check again shortly."
                  : "Checking your password…"}
            </p>
          )}
        </div>
        {!job ? (
          <>
            <label htmlFor="export-password">Current password</label>
            <div className="export-controls">
              <input
                type="password"
                id="export-password"
                name="export-password"
                autoComplete="current-password"
                minLength={15}
                maxLength={128}
                required
                disabled={disabled || busy}
              />
              <button
                className="save-preferences"
                type="submit"
                disabled={disabled || busy}
              >
                Prepare export
              </button>
            </div>
          </>
        ) : (
          <div className="export-controls">
            <button
              type="button"
              className="save-preferences"
              disabled={disabled || busy}
              onClick={() => void run(ready ? "download" : "poll")}
            >
              {ready ? "Download JSON" : "Check progress"}
            </button>
            {ready && (
              <button type="button" disabled={disabled || busy} onClick={reset}>
                New export
              </button>
            )}
          </div>
        )}
      </form>
    </details>
  );
}
