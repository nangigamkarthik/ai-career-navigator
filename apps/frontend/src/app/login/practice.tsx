"use client";
import { useState, useEffect, useEffectEvent } from "react";
import createClient from "openapi-fetch";
import type {
  components,
  paths,
} from "../../../../../packages/api-contracts/schema";
import "./practice.css";

type Schema = components["schemas"];
type Session = Schema["PracticeSession"];
const api = createClient<paths>({ credentials: "omit", cache: "no-store" });
const root = "/api/v1/interviews";
const detail = "/api/v1/interviews/{id}";
const categories = {
  mixed: "Mixed",
  technical: "Technical",
  behavioral: "Behavioral",
  hr: "HR",
  project: "Project",
};
function read<T>(r: { data?: T; response: Response }): T {
  if (!r.response.ok || !r.data) throw r.response.status;
  return r.data;
}

function Review({ question: q }: { question: Schema["PracticeQuestion"] }) {
  const cues = q.feedback ?? [];
  return (
    <article className="practice-review">
      <h3>
        {categories[q.category]} · {cues.filter((s) => s.example).length} of{" "}
        {cues.length} cues found
      </h3>
      <p>{q.prompt}</p>
      <blockquote>{q.answer}</blockquote>
      <ul>
        {cues.map((s) => (
          <li key={s.label}>
            <strong>{s.label}</strong>{" "}
            {s.example ? <span>“{s.example}”</span> : <>· {s.tip}</>}
          </li>
        ))}
      </ul>
    </article>
  );
}

export default function Practice({
  jobs,
  access,
}: {
  jobs: Schema["JobSummary"][];
  access: () => string | undefined;
}) {
  const [history, setHistory] = useState<Schema["PracticeSummary"][]>([]);
  const [session, setSession] = useState<Session>();
  const [job, setJob] = useState("");
  const [category, setCategory] = useState<Session["category"]>("mixed");
  const [difficulty, setDifficulty] = useState<Session["difficulty"]>("medium");
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [removing, setRemoving] = useState(false);
  const [feedback, setFeedback] = useState(false);
  const available = jobs.filter((j) => j.confirmed);
  const headers = () => ({ Authorization: "Bearer " + access() });
  const done = (session?.revision ?? 1) - 1;
  const current = session?.questions[done];

  async function refresh() {
    setHistory(read(await api.GET(root, { headers: headers() })));
  }
  function show(item?: Session, review = false) {
    setSession(item);
    setFeedback(review);
    setAnswer("");
    setRemoving(false);
  }
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setRemoving(false);
    try {
      await action();
    } catch (code) {
      if (code === 409 || code === 404) {
        show();
        try {
          await refresh();
          setError(
            "The job or session changed. Open the saved session again or reload your jobs.",
          );
        } catch {
          setError("Unable to refresh. Reload practice history.");
        }
      } else
        setError(
          code === 401
            ? "Sign in again."
            : code === 422
              ? "Check your choices and enter 1 to 4,000 characters."
              : "Could not verify the change. Reload practice history before starting again.",
        );
    } finally {
      setBusy(false);
    }
  }
  const init = useEffectEvent(() => void run(refresh));
  useEffect(() => {
    const t = setTimeout(() => init(), 0);
    return () => clearTimeout(t);
  }, []);
  async function back() {
    show();
    await refresh();
  }
  async function start() {
    show(
      read(
        await api.POST(root, {
          headers: headers(),
          body: { job_id: job, category, difficulty },
        }),
      ),
    );
  }
  async function open(id: string) {
    show(
      read(
        await api.GET(detail, { headers: headers(), params: { path: { id } } }),
      ),
    );
  }
  async function send() {
    if (!session || !current) return;
    show(
      read(
        await api.POST("/api/v1/interviews/{id}/answers", {
          headers: headers(),
          params: { path: { id: session.id } },
          body: { question_id: current.id, answer },
        }),
      ),
      true,
    );
  }
  async function remove() {
    if (!session) return;
    const res = await api.DELETE(detail, {
      headers: headers(),
      params: {
        path: { id: session.id },
        header: { "If-Match": '"' + session.revision + '"' },
      },
    });
    if (!res.response.ok) throw res.response.status;
    await back();
  }
  return (
    <section className="practice" aria-label="Mock interview">
      <fieldset disabled={busy}>
        <div className="career-heading">
          <h2>Mock interview</h2>
          <button onClick={() => void run(back)}>
            {session ? "Back to practice history" : "Reload practice history"}
          </button>
        </div>
        <p>
          Practice with a confirmed posting. Local checks highlight English
          phrases that suggest answer structure. Check technical accuracy
          yourself.
        </p>
        {error && <p role="alert">{error}</p>}
        {!session ? (
          <>
            {available.length ? (
              <>
                <div className="career-fields">
                  <label className="wide">
                    Practice job
                    <select
                      value={job}
                      onChange={(e) => setJob(e.target.value)}
                    >
                      <option value="">Choose a confirmed job</option>
                      {available.map((j) => (
                        <option key={j.id} value={j.id}>
                          {j.title} · {j.company ?? "Version " + j.number}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Question type
                    <select
                      value={category}
                      onChange={(e) =>
                        setCategory(e.target.value as Session["category"])
                      }
                    >
                      {Object.entries(categories).map(([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Difficulty
                    <select
                      value={difficulty}
                      onChange={(e) =>
                        setDifficulty(e.target.value as Session["difficulty"])
                      }
                    >
                      <option value="easy">Easy</option>
                      <option value="medium">Medium</option>
                      <option value="hard">Hard</option>
                    </select>
                  </label>
                </div>
                <div className="career-actions">
                  <span>
                    {category === "mixed"
                      ? "4 questions · One of each type"
                      : "3 focused questions"}
                  </span>
                  <button
                    className="primary"
                    disabled={!job}
                    onClick={() => void run(start)}
                  >
                    Start practice
                  </button>
                </div>
              </>
            ) : (
              <p>Confirm a job in Job matching to start practicing.</p>
            )}
            <div className="practice-history">
              <h3>Practice history</h3>
              {history.map((row) => (
                <div className="career-heading" key={row.id}>
                  <div>
                    <strong>
                      {row.title} · {categories[row.category]} ·{" "}
                      {row.difficulty}
                    </strong>
                    <p>
                      {new Date(row.created_at).toLocaleString()} ·{" "}
                      {row.revision - 1} of {row.total} answered
                    </p>
                  </div>
                  <button onClick={() => void run(() => open(row.id))}>
                    {row.ended_at ? "Review practice" : "Resume practice"}
                  </button>
                </div>
              ))}
              {!busy && !history.length && <p>No practice sessions yet.</p>}
            </div>
          </>
        ) : (
          <>
            <div className="practice-progress" role="status">
              <strong>
                {session.title} · v{session.number} ·{" "}
                {categories[session.category]} · {session.difficulty}
              </strong>
              <span>
                {session.ended_at ? "Practice complete · " : ""}
                {done} of {session.total} answered
              </span>
              <progress
                max={session.total}
                value={done}
                aria-label="Practice progress"
              />
            </div>
            {current && !feedback && (
              <>
                <div className="practice-prompt">
                  <strong>
                    {categories[current.category]} · Question {done + 1} ·{" "}
                    {current.source === "title"
                      ? "Based on job title"
                      : "Based on job requirement"}
                  </strong>
                  <p>{current.prompt}</p>
                </div>
                <div className="career-fields">
                  <label className="wide">
                    Your answer
                    <textarea
                      rows={5}
                      value={answer}
                      maxLength={4000}
                      onChange={(e) => setAnswer(e.target.value)}
                    />
                  </label>
                </div>
                <p>
                  Only submitted answers are saved. Leave out private details.
                  Each submission is final.
                </p>
                <div className="career-actions">
                  <span>{answer.length} / 4,000</span>
                  <button
                    className="primary"
                    disabled={!answer.trim()}
                    onClick={() => void run(send)}
                  >
                    Submit answer
                  </button>
                </div>
              </>
            )}
            {feedback && done > 0 && (
              <>
                <Review question={session.questions[done - 1]} />
                {current && (
                  <div className="career-actions">
                    <button
                      className="primary"
                      onClick={() => setFeedback(false)}
                    >
                      Next question
                    </button>
                  </div>
                )}
              </>
            )}
            {!!session.plan.length && (
              <div className="practice-prompt">
                <h3>Your preparation plan</h3>
                <ol>
                  {session.plan.map((tip) => (
                    <li key={tip}>{tip}</li>
                  ))}
                </ol>
              </div>
            )}
            {done > (feedback ? 1 : 0) && (
              <details>
                <summary>Review saved answers</summary>
                {session.questions
                  .slice(0, feedback ? done - 1 : done)
                  .map((q) => (
                    <Review key={q.id} question={q} />
                  ))}
              </details>
            )}
            <div className="career-actions">
              {removing ? (
                <>
                  <strong>
                    Delete all answers and feedback for this session?
                  </strong>
                  <button onClick={() => setRemoving(false)}>
                    Keep session
                  </button>
                  <button className="danger" onClick={() => void run(remove)}>
                    Delete session
                  </button>
                </>
              ) : (
                <button onClick={() => setRemoving(true)}>
                  Remove practice
                </button>
              )}
            </div>
          </>
        )}
      </fieldset>
    </section>
  );
}
