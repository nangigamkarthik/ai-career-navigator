"use client";
import { useState, useEffect, useEffectEvent } from "react";
import { ArrowLeft, Check, Minus } from "lucide-react";
import createClient from "openapi-fetch";
import type {
  components,
  paths,
} from "../../../../../packages/api-contracts/schema";
import Landscape from "../landscape";
import { useRoadmaps } from "./roadmaps";
import "./paths.css";

type Schema = components["schemas"];
const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
const route = "/api/v1/career-recommendations";
export default function CareerPaths({
  access,
  back,
  profile,
}: {
  access: () => string | undefined;
  back: () => void;
  profile: () => void;
}) {
  const [options, setOptions] = useState<Schema["PathOptions"]>();
  const roadmaps = useRoadmaps(access);
  const [choice, setChoice] = useState<[string, string]>([
    "backend",
    "analytics",
  ]);
  const [report, setReport] = useState<Schema["PathComparison"]>();
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const headers = () => ({ Authorization: "Bearer " + access() });
  async function run(refresh: boolean) {
    setBusy(true);
    setError("");
    setReport(undefined);
    try {
      let current = options;
      if (refresh) {
        const r = await api.GET(route, { headers: headers() });
        if (!r.data) throw r.response.status;
        current = r.data;
        setOptions(current);
      }
      if (!current?.snapshot_id) return;
      const answer = await api.POST(route, {
        headers: headers(),
        body: { snapshot_id: current.snapshot_id, path_ids: choice },
      });
      if (!answer.data) throw answer.response.status;
      setReport(answer.data);
    } catch (code) {
      setError(
        code === 401
          ? "Sign in again."
          : code === 409
            ? "Skills changed. Confirm them again in Career profile."
            : code === 404
              ? "Review unavailable. Reload to check your latest profile."
              : "Unable to compare paths. Try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  const start = useEffectEvent(() => void run(true));
  useEffect(() => {
    const timer = setTimeout(() => start(), 0);
    return () => clearTimeout(timer);
  }, []);
  return (
    <main className="career wrap paths">
      <button className="career-back" onClick={back}>
        <ArrowLeft size={16} />
        Account settings
      </button>
      <div className="profile-banner">
        <Landscape />
        <div className="profile-info">
          <h1>Career paths</h1>
          <p>Compare two study paths using your latest profile review.</p>
        </div>
      </div>
      <section className="career-panel" aria-busy={busy}>
        {roadmaps.panel}
        <h2>Compare skills</h2>
        <p>
          Each checklist has five example skills. Coverage measures confirmed
          evidence, not hiring chances or proficiency.
        </p>
        {options?.snapshot_id && (
          <fieldset disabled={busy} className="career-fields">
            {choice.map((value, i) => (
              <label key={i}>
                {i === 0 ? "First path" : "Second path"}
                <select
                  value={value}
                  onChange={(e) => {
                    setReport(undefined);
                    setError("");
                    setChoice(
                      i === 0
                        ? [e.target.value, choice[1]]
                        : [choice[0], e.target.value],
                    );
                  }}
                >
                  {options.paths.map((p) => (
                    <option
                      key={p.path_id}
                      value={p.path_id}
                      disabled={p.path_id === choice[1 - i]}
                    >
                      {p.title}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            <div className="wide career-heading">
              <span>Profile review {options.number}</span>
              <button className="primary" onClick={() => void run(false)}>
                Compare paths
              </button>
            </div>
          </fieldset>
        )}
        {busy && <p role="status">Checking reviewed skills…</p>}
        {error && (
          <div role="alert" className="career-error">
            {error}
            <button onClick={() => void run(true)}>Reload</button>
          </div>
        )}
        {options && !options.snapshot_id && !busy && !error && (
          <p role="status">
            Confirm skills in Career profile to start a comparison.
          </p>
        )}
        {report && (
          <>
            <p role="status">
              {report.paths[0].estimate === null
                ? "No skills in this review. Confirm skills to estimate coverage."
                : "Estimated skill coverage · " + report.rubric}
            </p>
            <div className="path-pair">
              {report.paths.map((p) => (
                <article key={p.path_id} aria-label={p.title}>
                  <h3>{p.title}</h3>
                  <strong>
                    {p.estimate === null ? "Not assessed" : p.estimate + "%"}
                  </strong>
                  {p.estimate !== null && (
                    <>
                      <span>
                        {p.skills.length - p.gaps.length} of {p.skills.length}{" "}
                        documented
                      </span>
                      <progress
                        aria-label={p.title + " coverage"}
                        value={p.estimate}
                        max={100}
                      />
                    </>
                  )}
                  <ul>
                    {p.evidence.map((e) => (
                      <li key={e.name}>
                        {e.fact_id ? <Check size={17} /> : <Minus size={17} />}
                        <div>
                          {e.name}
                          <small>
                            {e.fact_id
                              ? "Confirmed · Fact " + e.fact_id.slice(0, 8)
                              : "Needs evidence"}
                          </small>
                        </div>
                      </li>
                    ))}
                  </ul>
                  <h4>Practice project</h4>
                  <p>{p.project}</p>
                  {options?.snapshot_id &&
                    p.estimate !== null &&
                    roadmaps.button(p.path_id, p.title, options.snapshot_id)}
                </article>
              ))}
            </div>
            <p>
              “Needs evidence” means the skill was absent from this review. Add
              only skills you can support.
            </p>
          </>
        )}
        <div className="career-actions">
          <button onClick={profile}>Review profile</button>
        </div>
      </section>
    </main>
  );
}
