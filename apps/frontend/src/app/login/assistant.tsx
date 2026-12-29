"use client";
import { useState } from "react";
import createClient from "openapi-fetch";
import type {
  paths,
  components,
} from "../../../../../packages/api-contracts/schema";
const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
const examples = [
  "Is PostgreSQL a confirmed skill?",
  "Which jobs mention SQL?",
  "Which resumes mention Python?",
  "Which projects mention React?",
  "Where is Docker mentioned?",
];
const labels = {
  profile: "Confirmed fact",
  job: "Job requirement",
  resume: "Approved resume",
};
export default function Assistant({
  access,
}: {
  access: () => string | undefined;
}) {
  const [question, setQuestion] = useState("");
  const [reply, setReply] = useState<components["schemas"]["Answer"]>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  function edit(value: string) {
    setQuestion(value);
    setReply(undefined);
    setError("");
  }
  async function ask() {
    if (busy || !question.trim()) return;
    edit(question);
    setBusy(true);
    try {
      const result = await api.POST("/api/v1/assistant", {
        headers: { Authorization: "Bearer " + access() },
        body: { question: question.trim() },
      });
      if (result.data) setReply(result.data);
      else
        setError(
          result.response.status === 401
            ? "Sign in again to ask a question."
            : result.response.status === 422
              ? "Check your question and try again."
              : "Assistant unavailable. Try again shortly.",
        );
    } catch {
      setError("Connection interrupted. Please retry.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section aria-label="Career assistant" className="evidence-search">
      <h2>Career assistant</h2>
      <p>
        Check a skill or find a mention in your confirmed profile, 20 most
        recent approved resumes and current reviewed job requirements. Questions
        stay local. No chat history is saved.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void ask();
        }}
      >
        <fieldset className="career-fields" disabled={busy}>
          <label className="wide">
            Question template
            <select
              value={examples.includes(question) ? question : ""}
              onChange={(e) => edit(e.target.value)}
            >
              <option value="">Choose a question and edit the topic</option>
              {examples.map((q) => (
                <option key={q}>{q}</option>
              ))}
            </select>
          </label>
          <label className="wide">
            Your question
            <input
              value={question}
              autoComplete="off"
              maxLength={160}
              placeholder={examples[0]}
              onChange={(e) => edit(e.target.value)}
            />
          </label>
          <div className="wide career-heading">
            <button type="button" onClick={() => edit("")}>
              Clear question
            </button>
            <button
              type="submit"
              className="primary"
              disabled={!question.trim()}
            >
              Ask assistant
            </button>
          </div>
        </fieldset>
      </form>
      {error && (
        <p role="alert" className="career-error">
          {error}
        </p>
      )}
      <div role="status">
        {busy
          ? "Checking your evidence…"
          : reply && (
              <>
                <h3>
                  {reply.insufficient ? "Insufficient evidence" : "Answer"}
                </h3>
                <p>{reply.answer}</p>
                <p>
                  <strong>Next step</strong> · {reply.suggestion}
                </p>
              </>
            )}
      </div>
      {reply?.citations.map((c, i) => (
        <article className="job-finding" key={c.source + c.source_id}>
          <div className="career-heading">
            <strong>
              [{i + 1}] {labels[c.source]}
            </strong>
            <small>Revision {c.revision}</small>
          </div>
          <h3>{c.label}</h3>
          <blockquote>{c.excerpt}</blockquote>
          <details>
            <summary>Source details</summary>
            <small>Record {c.source_id}</small>
            <small>
              Field {c.path} · Characters {c.start + 1}–{c.end}
            </small>
          </details>
        </article>
      ))}
    </section>
  );
}
