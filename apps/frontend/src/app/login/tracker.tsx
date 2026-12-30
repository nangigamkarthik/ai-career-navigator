"use client";
import { useEffect, useEffectEvent, useState } from "react";
import createClient from "openapi-fetch";
import type {
  components,
  paths,
} from "../../../../../packages/api-contracts/schema";
import "./tracker.css";
import ApplicationDetails from "./application-details";
import ApplicationResume from "./application-resume";
import Interviews, { Agenda } from "./interviews";

type Schema = components["schemas"];
type Item = Schema["Application"];
type Status = Item["status"];
const labels: Record<Status, string> = {
  saved: "Saved",
  applied: "Applied",
  interview: "Interview",
  offer: "Offer",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};
const states = Object.keys(labels) as Status[];
const api = createClient<paths>({ credentials: "omit", cache: "no-store" });
const root = "/api/v1/applications";
const detail = "/api/v1/applications/{id}";
const when = (time: string) => new Date(time).toLocaleString();
function read<T>(r: { data?: T; response: Response }): T {
  if (!r.response.ok || !r.data) throw r.response.status;
  return r.data;
}

export default function Tracker({
  access,
  jobs,
}: {
  access: () => string | undefined;
  jobs: Schema["JobSummary"][];
}) {
  const [items, setItems] = useState<Item[]>([]);
  const [selected, setSelected] = useState("");
  const [job, setJob] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [confirm, setConfirm] = useState(false);
  const [table, setTable] = useState(false);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");
  const [sort, setSort] = useState("recent");
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);
  const due = items.filter(
    (a) => a.follow_up_at && Date.parse(a.follow_up_at) <= now,
  ).length;
  const headers = () => ({ Authorization: "Bearer " + access() });
  const available = jobs.filter((j) => j.confirmed);
  const visible = items.filter(
    (a) =>
      (!filter || filter === a.status) &&
      [a.title, a.company ?? ""].some((s) =>
        s.toLowerCase().includes(query.trim().toLowerCase()),
      ),
  );
  if (sort === "role") visible.sort((a, b) => a.title.localeCompare(b.title));
  if (sort === "follow")
    visible.sort(
      (a, b) =>
        (a.follow_up_at ? Date.parse(a.follow_up_at) : Infinity) -
        (b.follow_up_at ? Date.parse(b.follow_up_at) : Infinity),
    );
  const current = visible.find((a) => a.id === selected);
  function choose(id: string) {
    setSelected(id);
    setConfirm(false);
    setNotice("");
  }
  function resetFilters() {
    setQuery("");
    setFilter("");
  }
  async function refresh() {
    setItems(read(await api.GET(root, { headers: headers() })));
  }
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    setConfirm(false);
    try {
      await action();
      setNow(Date.now());
      return true;
    } catch (code) {
      if (code === 409 || code === 404) {
        try {
          await refresh();
          setError(
            "This record changed or is unavailable. Review the refreshed list before trying again. Reopen Job matching for updated postings.",
          );
        } catch {
          setItems([]);
          setError("Could not refresh applications. Reload the tracker.");
        }
      } else
        setError(
          code === 401
            ? "Sign in again."
            : code === 422
              ? "Check the job, status, dates and field lengths."
              : "Could not verify changes. Reload the tracker before retrying.",
        );
    } finally {
      setBusy(false);
    }
    return false;
  }
  const init = useEffectEvent(() => void run(refresh));
  useEffect(() => {
    const t = setTimeout(() => init(), 0);
    return () => clearTimeout(t);
  }, []);
  function show(item: Item) {
    setItems((old) => [item, ...old.filter((a) => a.id !== item.id)]);
    resetFilters();
    choose(item.id);
  }
  async function track() {
    const res = await api.POST(root, {
      headers: headers(),
      body: { job_id: job },
    });
    show(read(res));
    setJob("");
    setNotice(
      res.response.status === 201
        ? "Application saved."
        : "Already tracked. Opened the original record.",
    );
  }
  async function update(a: Item, status: Status) {
    const item = read(
      await api.PATCH(detail, {
        headers: headers(),
        params: { path: { id: a.id } },
        body: { status, revision: a.revision },
      }),
    );
    setItems((old) => [item, ...old.filter((x) => x.id !== item.id)]);
    if (filter) setFilter("");
    setNotice("Status updated to " + labels[item.status] + ".");
  }
  async function saveDetails(
    a: Item,
    values:
      | Schema["Details"]
      | Schema["ResumeLink"]
      | Schema["SaveRound"]
      | Schema["RemoveRound"],
  ) {
    const updated = read(
      await api.PATCH(detail, {
        headers: headers(),
        params: { path: { id: a.id } },
        body: values,
      }),
    );
    setItems((old) => old.map((x) => (x.id === updated.id ? updated : x)));
    setNotice(
      "remove_round_id" in values
        ? "Interview round removed."
        : "round_id" in values
          ? "Interview round saved."
          : "version_id" in values
            ? updated.resume_version
              ? "Resume linked."
              : "Resume unlinked."
            : "Application details saved.",
    );
  }
  async function remove(a: Item) {
    const r = await api.DELETE(detail, {
      headers: headers(),
      params: {
        path: { id: a.id },
        header: { "If-Match": '"' + a.revision + '"' },
      },
    });
    if (r.response.status !== 204) throw r.response.status;
    setItems((old) => old.filter((x) => x.id !== a.id));
    choose("");
    setNotice("Tracking removed. The job is still saved.");
  }
  function open(a: Item) {
    return (
      <button
        type="button"
        className="track-open"
        aria-pressed={a.id === selected}
        onClick={() => choose(a.id)}
      >
        {a.title}
        <small>
          {a.company || "Company unspecified"} · v{a.number}
        </small>
        {a.resume_version && (
          <small>
            Resume v{a.resume_version.number} ·{" "}
            {a.resume_version.id.slice(0, 8)}
          </small>
        )}
        {a.follow_up_at && (
          <small className="track-follow">
            {Date.parse(a.follow_up_at) <= now
              ? "Follow-up due"
              : "Next follow-up"}{" "}
            · {when(a.follow_up_at)}
          </small>
        )}
      </button>
    );
  }
  return (
    <section
      className="tracker"
      aria-label="Application tracker"
      aria-busy={busy}
    >
      <div className="career-heading">
        <h2>Application tracker</h2>
        <button disabled={busy} onClick={() => void run(refresh)}>
          Reload tracker
        </button>
      </div>
      <p>Record your progress here. No applications or messages are sent.</p>
      {error && (
        <p className="career-error" role="alert">
          {error}
        </p>
      )}
      <fieldset disabled={busy}>
        {available.length ? (
          <div className="track-inputs">
            <label>
              Confirmed job
              <select value={job} onChange={(e) => setJob(e.target.value)}>
                <option value="">Choose a posting</option>
                {available.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.title} · {j.company || "Company unspecified"} · v
                    {j.number}
                  </option>
                ))}
              </select>
            </label>
            <button
              className="primary"
              disabled={!job}
              onClick={() => void run(track)}
            >
              Track job
            </button>
          </div>
        ) : (
          <p>Choose New job and confirm its requirements to start tracking.</p>
        )}
        <p role="status">{busy ? "Checking applications…" : notice}</p>
        <Agenda
          items={items}
          now={now}
          open={(id) => {
            resetFilters();
            choose(id);
            requestAnimationFrame(() =>
              document.getElementById("rounds")?.focus(),
            );
          }}
        />
        {due > 0 && (
          <button
            type="button"
            onClick={() => {
              resetFilters();
              setSort("follow");
              setTable(true);
            }}
          >
            Follow-ups due · {due}
          </button>
        )}
        {items.length > 0 ? (
          <>
            <div className="track-inputs">
              <label>
                Find role or company
                <input
                  type="search"
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setConfirm(false);
                  }}
                />
              </label>
              <label>
                Filter by status
                <select
                  value={filter}
                  onChange={(e) => {
                    setFilter(e.target.value);
                    setConfirm(false);
                  }}
                >
                  <option value="">All statuses</option>
                  {states.map((s) => (
                    <option key={s} value={s}>
                      {labels[s]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Sort by
                <select value={sort} onChange={(e) => setSort(e.target.value)}>
                  <option value="recent">Latest status</option>
                  <option value="follow">Follow-up first</option>
                  <option value="role">Role A–Z</option>
                </select>
              </label>
            </div>
            <div className="career-actions">
              <strong>
                {visible.length} of {items.length}
              </strong>
              <button aria-pressed={!table} onClick={() => setTable(false)}>
                Board
              </button>
              <button aria-pressed={table} onClick={() => setTable(true)}>
                Table
              </button>
            </div>
            {!visible.length ? (
              <button onClick={resetFilters}>No matches · Clear filters</button>
            ) : table ? (
              <div className="track-table">
                <table aria-label="Applications">
                  <thead>
                    <tr>
                      <th>Role</th>
                      <th>Status</th>
                      <th>Status updated</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((a) => (
                      <tr key={a.id}>
                        <td>{open(a)}</td>
                        <td>{labels[a.status]}</td>
                        <td>{when(a.history[0].occurred_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="track-board">
                {states.map((s) => {
                  const group = visible.filter((a) => a.status === s);
                  return (
                    (!filter || s === filter) && (
                      <section key={s} aria-label={labels[s]}>
                        <strong>
                          {labels[s]} · {group.length}
                        </strong>
                        {group.map((a) => (
                          <div key={a.id}>{open(a)}</div>
                        ))}
                      </section>
                    )
                  );
                })}
              </div>
            )}
            {current && (
              <article className="track-detail">
                <div className="career-heading">
                  <h3>{current.title}</h3>
                  <strong>{labels[current.status]}</strong>
                </div>
                <p>
                  {current.company || "Company unspecified"} · Job version{" "}
                  {current.number}
                </p>
                {current.allowed.length ? (
                  <>
                    <h4>Record a change</h4>
                    <div className="career-actions">
                      {current.allowed.map((s) => (
                        <button
                          key={s}
                          onClick={() => void run(() => update(current, s))}
                        >
                          Mark {labels[s]}
                        </button>
                      ))}
                    </div>
                  </>
                ) : (
                  <p>This application is closed.</p>
                )}
                <Interviews
                  key={current.id}
                  item={current}
                  now={now}
                  save={(values) => run(() => saveDetails(current, values))}
                />
                <ApplicationResume
                  key={current.id + "/" + current.revision}
                  linked={current.resume_version}
                  load={(show) =>
                    void run(async () =>
                      show(
                        read(
                          await api.GET("/api/v1/applications/{id}/versions", {
                            headers: headers(),
                            params: { path: { id: current.id } },
                          }),
                        ),
                      ),
                    )
                  }
                  preview={(id, show) =>
                    void run(async () =>
                      show(
                        read(
                          await api.GET("/api/v1/resume-versions/{id}", {
                            headers: headers(),
                            params: { path: { id } },
                          }),
                        ),
                      ),
                    )
                  }
                  save={(version_id) =>
                    void run(() =>
                      saveDetails(current, {
                        revision: current.revision,
                        version_id,
                      }),
                    )
                  }
                />
                <ApplicationDetails
                  key={current.id}
                  item={current}
                  save={(values) => run(() => saveDetails(current, values))}
                />
                <h4>Status history</h4>
                <small>
                  Times shown in your local time zone, newest first.
                </small>
                <ol aria-label="Status history">
                  {current.history.map((e) => (
                    <li key={e.revision}>
                      <strong>{labels[e.status]}</strong>{" "}
                      <time dateTime={e.occurred_at}>
                        {when(e.occurred_at)}
                      </time>
                    </li>
                  ))}
                </ol>
                {confirm ? (
                  <>
                    <p>
                      Delete this tracking record, interviews, notes and
                      history? The job will remain.
                    </p>
                    <div className="career-actions">
                      <button onClick={() => setConfirm(false)}>Cancel</button>
                      <button
                        className="danger"
                        onClick={() => void run(() => remove(current))}
                      >
                        Delete tracking history
                      </button>
                    </div>
                  </>
                ) : (
                  <button onClick={() => setConfirm(true)}>
                    Stop tracking
                  </button>
                )}
              </article>
            )}
          </>
        ) : (
          !busy && !error && <p>No applications tracked yet.</p>
        )}
      </fieldset>
    </section>
  );
}
