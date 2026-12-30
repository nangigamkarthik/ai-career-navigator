"use client";
import { useState } from "react";
import type { components } from "../../../../../packages/api-contracts/schema";
type Item = components["schemas"]["Application"];
type Values = components["schemas"]["Details"];

function localTime(iso: string) {
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

export default function ApplicationDetails({
  item,
  save,
}: {
  item: Item;
  save: (values: Values) => Promise<boolean>;
}) {
  const [draft, setDraft] = useState<Values>();
  const [problem, setProblem] = useState("");
  const [time, setTime] = useState("");
  const original = item.follow_up_at ? localTime(item.follow_up_at) : "";
  function edit() {
    setDraft({
      revision: item.revision,
      notes: item.notes,
      recruiter: item.recruiter,
      applied_on: item.applied_on,
      follow_up_at: item.follow_up_at,
    });
    setTime(original);
    setProblem("");
  }
  async function submit() {
    if (!draft) return;
    let stamp = draft.follow_up_at;
    if (time !== original) {
      const d = new Date(time);
      if (time && (!Number.isFinite(d.getTime()) || localTime(time) !== time)) {
        setProblem("Choose a valid time in your local time zone.");
        return;
      }
      stamp = time ? d.toISOString() : null;
    }
    if (
      await save({
        ...draft,
        notes: draft.notes?.trim() || null,
        recruiter: draft.recruiter?.trim() || null,
        follow_up_at: stamp,
      })
    )
      setDraft(undefined);
  }
  return (
    <section className="application-details" aria-label="Application details">
      <h4>Application details</h4>
      <small>
        Follow-ups appear only in this tracker. Times use your device’s time
        zone.
      </small>
      {draft ? (
        <form
          autoComplete="off"
          onSubmit={(e) => {
            e.preventDefault();
            void submit();
          }}
        >
          <div className="track-inputs">
            <label>
              Recruiter contact
              <input
                maxLength={240}
                placeholder="Name, email or phone"
                value={draft.recruiter ?? ""}
                onChange={(e) =>
                  setDraft({ ...draft, recruiter: e.target.value })
                }
              />
            </label>
            <label>
              Application date
              <input
                type="date"
                max="9999-12-31"
                value={draft.applied_on ?? ""}
                onChange={(e) =>
                  setDraft({ ...draft, applied_on: e.target.value || null })
                }
              />
            </label>
            <label>
              Follow-up time
              <input
                type="datetime-local"
                max="9999-12-31T23:59"
                value={time}
                onChange={(e) => {
                  setTime(e.target.value);
                  setProblem("");
                }}
              />
            </label>
          </div>
          <label>
            Private notes
            <textarea
              rows={3}
              maxLength={4000}
              value={draft.notes ?? ""}
              onChange={(e) => setDraft({ ...draft, notes: e.target.value })}
            />
          </label>
          {problem && <p role="alert">{problem}</p>}
          {draft.revision !== item.revision && (
            <p role="alert">
              The record changed. Copy your draft before loading the latest
              details.
            </p>
          )}
          <div className="career-actions">
            <button type="button" onClick={() => setDraft(undefined)}>
              Cancel edit
            </button>
            {draft.revision === item.revision ? (
              <button type="submit" className="primary">
                Save details
              </button>
            ) : (
              <button type="button" onClick={edit}>
                Load latest details
              </button>
            )}
          </div>
        </form>
      ) : (
        <>
          <dl>
            <dt>Recruiter</dt>
            <dd>{item.recruiter || "Not recorded"}</dd>
            <dt>Applied on</dt>
            <dd>{item.applied_on || "Not recorded"}</dd>
            <dt>Follow-up</dt>
            <dd>
              {item.follow_up_at
                ? new Date(item.follow_up_at).toLocaleString()
                : "None scheduled"}
            </dd>
            <dt>Notes</dt>
            <dd>{item.notes || "No notes"}</dd>
          </dl>
          <button type="button" onClick={edit}>
            Edit details
          </button>
        </>
      )}
    </section>
  );
}
