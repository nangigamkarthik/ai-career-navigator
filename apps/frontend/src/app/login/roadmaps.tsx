"use client";
import { useState, useEffect, useEffectEvent, useRef } from "react";
import createClient from "openapi-fetch";
import type {
  components,
  paths,
} from "../../../../../packages/api-contracts/schema";
import { BookOpen, ExternalLink } from "lucide-react";

type Schema = components["schemas"];
const api = createClient<paths>({ credentials: "omit", cache: "no-store" });
type Plan = Schema["Roadmap"];
const route = "/api/v1/roadmaps";

function read<T>(r: { response: Response; data?: T }): T {
  if (!r.response.ok || !r.data) throw r.response.status;
  return r.data;
}

export function useRoadmaps(access: () => string | undefined) {
  const [plans, setPlans] = useState<Schema["PlanSummary"][]>([]);
  const [plan, setPlan] = useState<Plan>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const anchor = useRef<HTMLElement>(null);
  const headers = () => ({ Authorization: "Bearer " + access() });
  async function run(action: () => Promise<void>, focus = false) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
    } catch (status) {
      setError(
        status === 401
          ? "Sign in again."
          : status === 404
            ? "The plan or its review is no longer available. Reload plans."
            : status === 409
              ? "The profile review changed. Reopen Career paths to use the latest review."
              : "Could not verify saved progress. Reload plans and try again.",
      );
      if (status === 404) setPlan(undefined);
    } finally {
      setBusy(false);
      if (focus) requestAnimationFrame(() => anchor.current?.focus());
    }
  }
  function show(p: Plan) {
    setPlan(p);
    setPlans((old) =>
      old.some((item) => item.id === p.id)
        ? old.map((item) => (item.id === p.id ? p : item))
        : [p, ...old],
    );
  }
  async function open(id: string) {
    show(
      read(
        await api.GET("/api/v1/roadmaps/{id}", {
          headers: headers(),
          params: { path: { id } },
        }),
      ),
    );
  }
  async function refresh() {
    const list = read(await api.GET(route, { headers: headers() }));
    setPlans(list);
    if (plan && list.some((p) => p.id === plan.id)) await open(plan.id);
    else setPlan(undefined);
  }
  const initial = useEffectEvent(() => void run(refresh));
  useEffect(() => {
    const t = setTimeout(() => initial(), 0);
    return () => clearTimeout(t);
  }, []);
  async function save(path_id: string, snapshot_id: string) {
    const res = await api.POST(route, {
      headers: headers(),
      body: { path_id, snapshot_id },
    });
    show(read(res));
    setMessage(
      res.response.status === 201
        ? "Learning plan saved."
        : "Saved plan reopened.",
    );
  }
  async function toggle(p: Plan, task: Schema["StudyTask"]) {
    const res = await api.PATCH("/api/v1/roadmaps/{id}/tasks/{task_id}", {
      headers: headers(),
      params: { path: { id: p.id, task_id: task.id } },
      body: { revision: p.revision, completed: !task.completed },
    });
    if (res.response.status === 409) {
      await open(p.id);
      setMessage(
        "Another tab saved first. Latest progress loaded. Review it before trying again.",
      );
      return;
    }
    show(read(res));
    setMessage(task.completed ? "Task reopened." : "Progress saved.");
  }
  function button(path: string, title: string, snapshot: string) {
    const prior = plans.find(
      (p) => p.path_id === path && p.snapshot_id === snapshot,
    );
    return (
      <button
        type="button"
        className="plan-action"
        aria-label={(prior ? "Open plan for " : "Save plan for ") + title}
        disabled={busy}
        onClick={() =>
          void run(() => (prior ? open(prior.id) : save(path, snapshot)), true)
        }
      >
        <BookOpen size={16} />
        {prior ? "Open saved plan" : "Save learning plan"}
      </button>
    );
  }
  const panel = (
    <section
      ref={anchor}
      tabIndex={-1}
      aria-label="Learning plans"
      className="plan-library"
      aria-busy={busy}
    >
      <div className="career-heading">
        <h2>Learning plans</h2>
        <button disabled={busy} onClick={() => void run(refresh)}>
          Reload plans
        </button>
      </div>
      {error && (
        <p role="alert" className="career-error">
          {error}
        </p>
      )}
      {!plans.length && !error && !busy && (
        <p>Save a path below to turn its skill gaps into practice tasks.</p>
      )}
      {plans.length > 0 && (
        <label className="plan-select">
          Saved plan
          <select
            value={plan?.id ?? ""}
            disabled={busy}
            onChange={(e) => {
              const id = e.target.value;
              if (id) void run(() => open(id));
              else {
                setPlan(undefined);
                setMessage("");
              }
            }}
          >
            <option value="">Choose a saved plan</option>
            {plans.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title} · Review {p.number} · {p.completed}/{p.total}
              </option>
            ))}
          </select>
        </label>
      )}
      <div role="status">{busy ? "Checking saved plans…" : message}</div>
      {plan && (
        <div className="study-plan">
          <h3>
            {plan.title} · Review {plan.number}
          </h3>
          <div className="career-heading">
            <strong>
              {plan.completed === plan.total
                ? "Plan complete"
                : plan.completed + " of " + plan.total + " tasks complete"}
            </strong>
            <span>
              Est. {plan.remaining_hours} of {plan.estimated_hours} hours left
            </span>
          </div>
          <progress
            aria-label="Task progress"
            value={plan.completed}
            max={plan.total}
          />
          <ol>
            {plan.tasks.map((t) => (
              <li key={t.id}>
                <label>
                  <input
                    disabled={busy}
                    type="checkbox"
                    checked={t.completed}
                    onChange={() => void run(() => toggle(plan, t))}
                  />
                  <span>{t.label}</span>
                </label>
                <small>
                  Est. {t.hours} hours{" "}
                  {t.resource_url && (
                    <a
                      href={t.resource_url}
                      rel="noopener noreferrer"
                      target="_blank"
                    >
                      Project guide <ExternalLink size={13} />
                    </a>
                  )}
                </small>
              </li>
            ))}
          </ol>
          <p>
            Practice only. Checking a task leaves your profile unchanged.
            Removing the linked review also removes this plan.
          </p>
        </div>
      )}
    </section>
  );
  return { panel, button };
}
