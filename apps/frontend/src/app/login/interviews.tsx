"use client";
import { useState } from "react";
import type { components } from "../../../../../packages/api-contracts/schema";
import { localTime, reminder } from "./interview-time";
type Schema = components["schemas"];
type Round = Schema["InterviewRound"];
type Draft = Schema["SaveRound"];
type Item = Schema["Application"];
const modes = { video: "Video", phone: "Phone", in_person: "In person" };
const states = {
  scheduled: "Scheduled",
  completed: "Completed",
  cancelled: "Cancelled",
};
const when = (iso: string) => new Date(iso).toLocaleString();

export function Agenda({
  items,
  now,
  open,
}: {
  items: Item[];
  now: number;
  open: (id: string) => void;
}) {
  const upcoming = items
    .flatMap((a) =>
      a.rounds
        .filter(
          (r) => r.state === "scheduled" && Date.parse(r.starts_at) >= now,
        )
        .map((r) => ({ a, r })),
    )
    .sort((x, y) => Date.parse(x.r.starts_at) - Date.parse(y.r.starts_at));
  if (!upcoming.length) return null;
  return (
    <section className="round-agenda" aria-label="Upcoming interviews">
      <h3>Upcoming interviews · {upcoming.length}</h3>
      <small>All tracked applications · Local time</small>
      {upcoming.map(({ a, r }) => (
        <button key={r.id} type="button" onClick={() => open(a.id)}>
          <strong>
            {r.title} · {modes[r.mode]}
          </strong>
          <span>
            {a.title}
            {a.company ? " · " + a.company : ""}
          </span>
          <time dateTime={r.starts_at}>
            {reminder(r.starts_at, now)} · {when(r.starts_at)}
          </time>
        </button>
      ))}
    </section>
  );
}

export default function Interviews({
  item,
  now,
  save,
}: {
  item: Item;
  now: number;
  save: (data: Draft | Schema["RemoveRound"]) => Promise<boolean>;
}) {
  const [draft, setDraft] = useState<Draft>();
  const [deleting, setDeleting] = useState<{ id: string; revision: number }>();
  const [error, setError] = useState("");
  const [time, setTime] = useState("");
  function edit(r?: Round) {
    setDeleting(undefined);
    setError("");
    setTime(r ? localTime(r.starts_at) : "");
    setDraft({
      revision: item.revision,
      round_id: r?.id ?? null,
      title: r?.title ?? "",
      mode: r?.mode ?? "video",
      state: r?.state ?? "scheduled",
      notes: r?.notes ?? null,
      starts_at: r?.starts_at ?? "",
    });
  }
  async function submit() {
    if (!draft) return;
    const d = new Date(time);
    if (!Number.isFinite(d.getTime()) || localTime(time) !== time) {
      setError("Choose a valid local date and time.");
      return;
    }
    const starts_at =
      draft.starts_at && localTime(draft.starts_at) === time
        ? draft.starts_at
        : d.toISOString();
    if (
      await save({
        ...draft,
        title: draft.title.trim(),
        starts_at,
        notes: draft.notes?.trim() || null,
      })
    )
      setDraft(undefined);
  }
  function list(rows: Round[]) {
    return rows.map((r) => (
      <div className="round-entry" key={r.id}>
        <div className="career-heading">
          <strong>{r.title}</strong>
          <span>
            {r.state === "scheduled"
              ? reminder(r.starts_at, now)
              : states[r.state]}
          </span>
        </div>
        <time dateTime={r.starts_at}>
          {when(r.starts_at)} · {modes[r.mode]}
        </time>
        {r.notes && <p>{r.notes}</p>}
        {!draft && !deleting && (
          <div className="career-actions">
            <button
              type="button"
              aria-label={"Edit " + r.title}
              onClick={() => edit(r)}
            >
              Edit round
            </button>
            <button
              type="button"
              aria-label={"Remove " + r.title}
              onClick={() => setDeleting({ id: r.id, revision: item.revision })}
            >
              Remove
            </button>
          </div>
        )}
        {deleting?.id === r.id && (
          <>
            <p>Delete this round and its notes permanently?</p>
            <div className="career-actions">
              <button onClick={() => setDeleting(undefined)}>Keep round</button>
              <button
                className="danger"
                onClick={async () => {
                  await save({
                    revision: deleting.revision,
                    remove_round_id: r.id,
                  });
                  setDeleting(undefined);
                }}
              >
                Delete round
              </button>
            </div>
          </>
        )}
      </div>
    ));
  }
  const scheduled = item.rounds.filter((r) => r.state === "scheduled");
  const past = item.rounds.filter((r) => r.state !== "scheduled").reverse();
  return (
    <section
      className="application-details"
      aria-label="Interview rounds"
      id="rounds"
      tabIndex={-1}
    >
      <div className="career-heading">
        <h4>Interview rounds</h4>
        {!draft && !deleting && (
          <button onClick={() => edit()}>Add round</button>
        )}
      </div>
      <small>
        Local time · Reminders appear only here. Round changes leave the
        application status unchanged.
      </small>
      {draft && (
        <form
          autoComplete="off"
          onSubmit={(e) => {
            e.preventDefault();
            void submit();
          }}
        >
          <div className="track-inputs">
            <label>
              Round name
              <input
                required
                maxLength={120}
                placeholder="Technical interview"
                value={draft.title}
                onChange={(e) => setDraft({ ...draft, title: e.target.value })}
              />
            </label>
            <label>
              Interview time
              <input
                type="datetime-local"
                required
                max="9999-12-31T23:59"
                value={time}
                onChange={(e) => {
                  setTime(e.target.value);
                  setError("");
                }}
              />
            </label>
          </div>
          <div className="track-inputs">
            <label>
              Interview mode
              <select
                value={draft.mode}
                onChange={(e) =>
                  setDraft({ ...draft, mode: e.target.value as Draft["mode"] })
                }
              >
                {Object.entries(modes).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Round status
              <select
                value={draft.state}
                onChange={(e) =>
                  setDraft({
                    ...draft,
                    state: e.target.value as Draft["state"],
                  })
                }
              >
                {Object.entries(states).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Preparation notes
            <textarea
              rows={3}
              maxLength={4000}
              placeholder="Questions to ask or topics to review"
              value={draft.notes ?? ""}
              onChange={(e) => setDraft({ ...draft, notes: e.target.value })}
            />
          </label>
          {error && <p role="alert">{error}</p>}
          {draft.revision !== item.revision && (
            <p role="alert">
              The application changed. Copy any notes, discard the draft and
              reopen the round.
            </p>
          )}
          <div className="career-actions">
            <button type="button" onClick={() => setDraft(undefined)}>
              Discard draft
            </button>
            <button
              type="submit"
              className="primary"
              disabled={!draft.title.trim() || draft.revision !== item.revision}
            >
              Save round
            </button>
          </div>
        </form>
      )}
      {!item.rounds.length && !draft && <p>No interviews recorded yet.</p>}
      {list(scheduled)}
      {past.length > 0 && (
        <>
          <h4>Interview history</h4>
          {list(past)}
        </>
      )}
    </section>
  );
}
