"use client";
import { useEffect, useEffectEvent, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Plus,
  Trash2,
  ClipboardCheck,
  MessagesSquare,
  BriefcaseBusiness,
  ChartNoAxesColumn,
  Search,
} from "lucide-react";
import createClient from "openapi-fetch";
import type {
  paths,
  components,
} from "../../../../../packages/api-contracts/schema";
import Landscape from "../landscape";
import Tailoring from "./tailoring";
import EvidenceSearch from "./evidence-search";
import Assistant from "./assistant";
import Tracker from "./tracker";
import Practice from "./practice";

type Types = components["schemas"];
type Job = Types["Job"];
type Requirement = Types["Requirement"];
type Match = Types["Match"];
const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
const categories: Requirement["category"][] = [
  "skill",
  "experience",
  "keyword",
  "project",
  "responsibility",
  "education",
  "location",
  "eligibility",
];
const percent = (value: number | null) =>
  value === null ? "Not assessed" : value.toFixed(2) + "%";
class Problem extends Error {}
function unwrap<T>(result: {
  data?: T;
  response: Response;
  error?: Types["Problem"];
}): T {
  if (!result.response.ok) {
    const status = result.response.status;
    const message = result.error?.error.message;
    throw new Problem(
      status === 401
        ? "Sign in again."
        : status === 404
          ? "The source is no longer available. Reload your jobs."
          : status === 413
            ? "This posting is too large."
            : message || "Unable to save. Check the fields and try again.",
    );
  }
  return result.data!;
}

export function locate(
  source: string,
  value: string,
  previous?: Requirement,
): Requirement["span"] | null {
  if (previous?.text === value) return previous.span;
  const index = source.indexOf(value);
  if (!value || index < 0) return null;
  const start = Array.from(source.slice(0, index)).length;
  return [start, start + Array.from(value).length];
}

function Results({ match }: { match: Match }) {
  return (
    <section className="comparison">
      <h2>{match.title}</h2>
      <p>
        Job v{match.number} · Profile review {match.snapshot_number} ·{" "}
        {match.inputs.document_id
          ? "Resume revision " + match.inputs.document_revision
          : "Selected facts"}{" "}
        · {match.evaluated_on} · {match.policy}
      </p>
      <div className="metric-row">
        {[
          ["Overall coverage", percent(match.score)],
          ["Skills coverage", percent(match.skills_score)],
          ["Weight assessed", match.weight + " / 100"],
        ].map(([key, value]) => (
          <div key={key}>
            {key}
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <p className="estimate">{match.label}</p>
      {match.warnings.map((w) => (
        <p className="job-warning" key={w}>
          {w}
        </p>
      ))}
      <h3>Score breakdown</h3>
      {match.components.map((c) => (
        <div className="component-line" key={c.name}>
          <div>
            <b>{c.name}</b>
            <small>Weight {c.weight}</small>
          </div>
          {c.total ? (
            <>
              <progress aria-label={c.name} max={c.total} value={c.covered} />
              <strong>
                {c.covered} / {c.total}
              </strong>
            </>
          ) : (
            <span>{c.reason}</span>
          )}
        </div>
      ))}
      <h3>Evidence and next steps</h3>
      {match.findings.map((f, i) => (
        <article className="job-finding" key={i}>
          <div className="career-heading">
            <strong>{f.term}</strong>
            <span data-status={f.status}>{f.status}</span>
          </div>
          <small>
            {f.priority} · {f.category}
          </small>
          <p>{f.advice}</p>
          <details>
            <summary>View source and evidence</summary>
            <p>Posting · {f.source}</p>
            {f.evidence.map((e) => (
              <p key={e.id}>
                {e.label} · {e.detail}
              </p>
            ))}
            {!f.evidence.length && <p>No supporting evidence cited.</p>}
          </details>
        </article>
      ))}
    </section>
  );
}

export default function Jobs({
  access,
  back,
  profile,
}: {
  access: () => string | undefined;
  back: () => void;
  profile: () => void;
}) {
  const [space, setSpace] = useState<Types["Workspace"]>();
  const [searching, setSearching] = useState<
    "search" | "assistant" | "tracker" | "practice" | false
  >(false);
  const [documents, setDocuments] = useState<Types["Summary"][]>([]);
  const [doc, setDoc] = useState("");
  const [text, setText] = useState("");
  const [job, setJob] = useState<Job>();
  const [editing, setEditing] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [match, setMatch] = useState<Match>();
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [removing, setRemoving] = useState(false);
  const headers = () => ({ Authorization: "Bearer " + access() });
  const file = documents.find((d) => d.id === doc);
  function change(value?: Job) {
    setSearching(false);
    setJob(value);
    setEditing(Boolean(value && !value.confirmed));
    setMatch(undefined);
    setDirty(false);
    setRemoving(false);
    setError("");
    setSelected([]);
    setDoc("");
  }
  function leave(action: () => void) {
    if (dirty && !window.confirm("Discard unsaved edits?")) return;
    action();
  }
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(
        e instanceof Problem
          ? e.message
          : "Connection interrupted. Reload jobs to check what was saved.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function load() {
    const [jobs, docs] = await Promise.all([
      api.GET("/api/v1/jobs", { headers: headers() }),
      api.GET("/api/v1/documents", { headers: headers() }),
    ]);
    setSpace(unwrap(jobs));
    setDocuments(unwrap(docs).filter((item) => item.state === "succeeded"));
  }
  const start = useEffectEvent(() => void run(load));
  useEffect(() => {
    const t = window.setTimeout(() => start(), 0);
    return () => window.clearTimeout(t);
  }, []);
  async function open(id: string) {
    const target = unwrap(
      await api.GET("/api/v1/jobs/{id}", {
        headers: headers(),
        params: { path: { id } },
      }),
    );
    change(target);
  }
  async function create() {
    const saved = unwrap(
      await api.POST("/api/v1/jobs", { headers: headers(), body: { text } }),
    );
    change(saved);
    setText("");
    await load();
  }
  function edit(fields: Partial<Job>) {
    setJob({ ...job!, ...fields });
    setDirty(true);
  }
  function update(index: number, fields: Partial<Requirement>) {
    edit({
      requirements: job!.requirements.map((r, i) =>
        i === index ? { ...r, ...fields } : r,
      ),
    });
  }
  async function save(confirm: boolean) {
    if (!job) return;
    const requirements = job.requirements.map((r) => {
      const value = r.text.trim();
      const span = locate(job.text, value);
      if (!span)
        throw new Problem("Copy each term exactly from the original posting.");
      const original = Array.from(job.text)
        .slice(...r.span)
        .join("");
      return {
        ...r,
        text: value,
        span: original === value ? r.span : span,
        skill_id: null,
      };
    });
    const saved = unwrap(
      await api.POST("/api/v1/jobs/{id}/revisions", {
        headers: headers(),
        params: { path: { id: job.id } },
        body: {
          title: job.title,
          company: job.company?.trim() || null,
          requirements,
          confirm,
        },
      }),
    );
    change(saved);
    await load();
  }
  async function remove() {
    if (!job) return;
    unwrap(
      await api.DELETE("/api/v1/jobs/{id}", {
        headers: headers(),
        params: {
          path: { id: job.id },
          header: { "If-Match": '"' + job.number + '"' },
        },
      }),
    );
    change();
    await load();
  }
  async function compare() {
    if (!job || !space?.snapshot_id) return;
    const saved = unwrap(
      await api.POST("/api/v1/matches", {
        headers: headers(),
        body: {
          job_id: job.id,
          snapshot_id: space.snapshot_id,
          fact_ids: selected,
          document_id: file?.id,
          document_revision: file?.revision,
        },
      }),
    );
    setMatch(saved);
    await load();
  }
  async function history(id: string) {
    const saved = unwrap(
      await api.GET("/api/v1/matches/{id}", {
        headers: headers(),
        params: { path: { id } },
      }),
    );
    change();
    setMatch(saved);
  }
  return (
    <main className="wrap career jobs">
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
            <BriefcaseBusiness size={16} />
            Career tools
          </div>
          <h1>Job matching</h1>
          <p>Compare a posting with evidence you’ve reviewed.</p>
        </div>
      </div>
      <div className="career-layout">
        <nav aria-label="Job library">
          <button
            aria-current={!job && !match && !searching ? "page" : undefined}
            disabled={busy}
            onClick={() => leave(() => change())}
          >
            <Plus size={17} />
            New job
          </button>
          <button
            disabled={busy}
            aria-current={searching === "search" ? "page" : undefined}
            onClick={() =>
              leave(() => {
                change();
                setSearching("search");
              })
            }
          >
            <Search size={17} /> Search evidence
          </button>
          <button
            disabled={busy}
            aria-current={searching === "assistant" ? "page" : undefined}
            onClick={() =>
              leave(() => {
                change();
                setSearching("assistant");
              })
            }
          >
            <BriefcaseBusiness size={17} /> Career assistant
          </button>
          <button
            disabled={busy}
            aria-current={searching === "tracker" ? "page" : undefined}
            onClick={() =>
              leave(() => {
                change();
                setSearching("tracker");
              })
            }
          >
            <ClipboardCheck size={17} /> Application tracker
          </button>
          <button
            disabled={busy}
            aria-current={searching === "practice" ? "page" : undefined}
            onClick={() =>
              leave(() => {
                change();
                setSearching("practice");
              })
            }
          >
            <MessagesSquare size={17} /> Mock interview
          </button>
          {!!space?.jobs.length && <small>Saved jobs</small>}
          {space?.jobs.map((j) => (
            <button
              key={j.id}
              aria-current={j.id === job?.id && !match ? "page" : undefined}
              disabled={busy}
              onClick={() => leave(() => void run(() => open(j.id)))}
            >
              <ClipboardCheck size={16} />
              <span>
                {j.title}
                <small>
                  {j.company ? j.company + " · " : ""}v{j.number} ·{" "}
                  {j.confirmed ? "Confirmed" : "Draft"}
                </small>
              </span>
            </button>
          ))}
          {!!space?.matches.length && <small>Recent comparisons</small>}
          {space?.matches.map((m) => (
            <button
              key={m.id}
              disabled={busy}
              aria-current={match?.id === m.id ? "page" : undefined}
              onClick={() => leave(() => void run(() => history(m.id)))}
            >
              <ChartNoAxesColumn size={16} />
              <span>
                {m.title}
                <small>
                  {percent(m.score)} · v{m.number} · {m.evaluated_on}
                </small>
              </span>
            </button>
          ))}
        </nav>
        <section className="career-panel" aria-busy={busy}>
          {error && (
            <div className="career-error" role="alert">
              {error}
              <button
                onClick={() =>
                  leave(
                    () =>
                      void run(async () => {
                        change();
                        await load();
                      }),
                  )
                }
              >
                Reload jobs
              </button>
            </div>
          )}
          <fieldset disabled={busy}>
            {searching === "practice" ? (
              <Practice access={access} jobs={space?.jobs ?? []} />
            ) : searching === "tracker" ? (
              <Tracker access={access} jobs={space?.jobs ?? []} />
            ) : searching === "assistant" ? (
              <Assistant access={access} />
            ) : searching ? (
              <EvidenceSearch access={access} />
            ) : match ? (
              <>
                <Tailoring key={match.id} match={match} access={access} />
                <Results match={match} />
                {job && (
                  <div className="career-actions">
                    <button onClick={() => setMatch(undefined)}>
                      Change evidence
                    </button>
                  </div>
                )}
              </>
            ) : !job ? (
              <>
                <h2>Paste a job description</h2>
                <p>
                  Use a posting you have permission to process. Review the
                  suggested requirements before comparing.
                </p>
                <div className="career-fields">
                  <label className="wide">
                    Job description
                    <textarea
                      rows={10}
                      maxLength={50000}
                      value={text}
                      placeholder={
                        "Title: Data analyst\nCompany: Example Studio\nRequired: Python and SQL\nPreferred: Docker"
                      }
                      onChange={(e) => setText(e.target.value)}
                    />
                  </label>
                </div>
                <div className="career-heading">
                  <small>{text.length.toLocaleString()} / 50,000</small>
                  <button
                    className="primary"
                    disabled={!text.trim()}
                    onClick={() => void run(create)}
                  >
                    Review requirements <ArrowRight size={16} />
                  </button>
                </div>
              </>
            ) : (
              <>
                <div className="career-heading">
                  <h2>{editing ? "Review requirements" : job.title}</h2>
                  <span className="review-number">Version {job.number}</span>
                </div>
                <details open={editing}>
                  <summary>Original posting</summary>
                  <p className="posting">{job.text}</p>
                </details>
                {job.warnings.map((w) => (
                  <p className="job-warning" key={w}>
                    {w}
                  </p>
                ))}
                {editing ? (
                  <>
                    <div className="career-fields">
                      <label>
                        Job title
                        <input
                          maxLength={160}
                          value={job.title}
                          onChange={(e) => edit({ title: e.target.value })}
                        />
                      </label>
                      <label>
                        Company
                        <input
                          maxLength={160}
                          value={job.company ?? ""}
                          onChange={(e) => edit({ company: e.target.value })}
                        />
                      </label>
                    </div>
                    <p>
                      Use exact phrases from the posting. Set unclear priorities
                      to Unknown to exclude them from scoring.
                    </p>
                    {job.requirements.map((r, i) => (
                      <div className="term-row career-fields" key={i}>
                        <label>
                          Term {i + 1}
                          <input
                            value={r.text}
                            maxLength={500}
                            onChange={(e) =>
                              update(i, { text: e.target.value })
                            }
                          />
                        </label>
                        <label>
                          Category
                          <select
                            aria-label={"Category " + (i + 1)}
                            value={r.category}
                            onChange={(e) =>
                              update(i, {
                                category: e.target
                                  .value as Requirement["category"],
                              })
                            }
                          >
                            {categories.map((c) => (
                              <option key={c}>{c}</option>
                            ))}
                          </select>
                        </label>
                        <label>
                          Priority
                          <select
                            aria-label={"Priority " + (i + 1)}
                            value={r.priority}
                            onChange={(e) =>
                              update(i, {
                                priority: e.target
                                  .value as Requirement["priority"],
                              })
                            }
                          >
                            {["required", "preferred", "unknown"].map((p) => (
                              <option value={p} key={p}>
                                {p[0].toUpperCase() + p.slice(1)}
                              </option>
                            ))}
                          </select>
                        </label>
                        <button
                          aria-label={"Remove term " + (i + 1)}
                          onClick={() =>
                            edit({
                              requirements: job.requirements.filter(
                                (_, n) => n !== i,
                              ),
                            })
                          }
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    ))}
                    <button
                      disabled={job.requirements.length >= 100}
                      onClick={() =>
                        edit({
                          requirements: [
                            ...job.requirements,
                            {
                              category: "keyword",
                              priority: "unknown",
                              text: "",
                              span: [0, 0],
                            },
                          ],
                        })
                      }
                    >
                      <Plus size={16} />
                      Add term
                    </button>
                    <div className="career-actions">
                      <button onClick={() => void run(() => save(false))}>
                        Save draft
                      </button>
                      <button
                        className="primary"
                        disabled={!job.title.trim()}
                        onClick={() => void run(() => save(true))}
                      >
                        Confirm requirements
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="career-heading">
                      <strong>{job.requirements.length} reviewed terms</strong>
                      <button onClick={() => setEditing(true)}>
                        Edit requirements
                      </button>
                    </div>
                    <h3>Choose resume evidence</h3>
                    {!space?.snapshot_id ? (
                      <>
                        <p>
                          Confirm at least one entry in your career profile to
                          compare it.
                        </p>
                        <button onClick={profile}>Career profile</button>
                      </>
                    ) : (
                      <>
                        <div className="career-fields">
                          <label className="wide">
                            Resume source
                            <select
                              value={doc}
                              onChange={(e) => setDoc(e.target.value)}
                            >
                              <option value="">
                                Selected profile entries only
                              </option>
                              {documents.map((d) => (
                                <option key={d.id} value={d.id}>
                                  {d.format.toUpperCase()} ·{" "}
                                  {new Date(d.created_at).toLocaleString()} · v
                                  {d.revision}
                                </option>
                              ))}
                            </select>
                          </label>
                        </div>
                        <p>
                          Profile review {space.snapshot_number} · Select
                          evidence relevant to this role. Include only
                          experience that counts toward the minimum.{" "}
                          {file &&
                            "Terms must also appear in the reviewed file."}
                        </p>
                        {space.facts.map((f) => (
                          <label className="fact-choice" key={f.id}>
                            <input
                              type="checkbox"
                              checked={selected.includes(f.id)}
                              onChange={(e) =>
                                setSelected(
                                  e.target.checked
                                    ? [...selected, f.id]
                                    : selected.filter((id) => id !== f.id),
                                )
                              }
                            />
                            <span>
                              <b>{f.label}</b>
                              <small>{f.detail}</small>
                            </span>
                          </label>
                        ))}
                        <div className="career-actions">
                          <button
                            disabled={!selected.length}
                            className="primary"
                            onClick={() => void run(compare)}
                          >
                            Compare evidence <ArrowRight size={16} />
                          </button>
                        </div>
                      </>
                    )}
                  </>
                )}
                <div className="career-actions">
                  {removing ? (
                    <>
                      <strong>
                        Delete this job, all revisions, comparisons, interviews,
                        practice answers and application history?
                      </strong>
                      <button onClick={() => setRemoving(false)}>Cancel</button>
                      <button
                        className="danger"
                        onClick={() => void run(remove)}
                      >
                        Delete permanently
                      </button>
                    </>
                  ) : (
                    <button onClick={() => setRemoving(true)}>
                      Delete job
                    </button>
                  )}
                </div>
              </>
            )}
          </fieldset>
        </section>
      </div>
    </main>
  );
}
