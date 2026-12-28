"use client";
import { useState } from "react";
import { Search } from "lucide-react";
import createClient from "openapi-fetch";
import type {
  paths,
  components,
} from "../../../../../packages/api-contracts/schema";

type Types = components["schemas"];
const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
const labels = {
  profile: "Confirmed fact",
  resume: "Approved resume",
  job: "Job requirement",
};

export default function EvidenceSearch({
  access,
}: {
  access: () => string | undefined;
}) {
  const [query, setQuery] = useState("");
  const [mode, setMode] =
    useState<NonNullable<Types["SearchRequest"]["mode"]>>("keyword");
  const [source, setSource] = useState<Types["SearchRequest"]["source"]>("all");
  const [response, setResponse] = useState<Types["SearchResponse"]>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  function clear() {
    setResponse(undefined);
    setError("");
  }
  async function submit() {
    if (!query.trim() || busy) return;
    clear();
    setBusy(true);
    try {
      const reply = await api.POST("/api/v1/search", {
        headers: { Authorization: "Bearer " + access() },
        body: { query: query.trim(), source, mode },
      });
      if (reply.data) setResponse(reply.data);
      else
        setError(
          reply.response.status === 401
            ? "Sign in again to search."
            : reply.response.status === 422
              ? "Check your keywords and source."
              : "Search unavailable. Try again shortly.",
        );
    } catch {
      setError("Connection interrupted. Try the search again.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="evidence-search" aria-label="Evidence search">
      <h2>Search evidence</h2>
      <p>
        Find keywords in confirmed profile facts, your 20 most recent approved
        resumes and requirements from current confirmed jobs.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <fieldset className="career-fields" disabled={busy}>
          <label>
            Keywords
            <input
              type="search"
              autoComplete="off"
              maxLength={160}
              value={query}
              placeholder="Try PostgreSQL"
              onChange={(e) => {
                setQuery(e.target.value);
                clear();
              }}
            />
          </label>
          <label>
            Search in
            <select
              value={source}
              onChange={(e) => {
                setSource(e.target.value as Types["SearchRequest"]["source"]);
                clear();
              }}
            >
              <option value="all">All sources</option>
              <option value="profile">Profile facts</option>
              <option value="resume">Approved resumes</option>
              <option value="job">Job requirements</option>
            </select>
          </label>
          <label className="wide">
            Search method
            <select
              value={mode}
              onChange={(e) => {
                setMode(e.target.value as typeof mode);
                clear();
              }}
            >
              <option value="keyword">Keywords</option>
              <option value="semantic">Related meaning · MiniLM</option>
              <option value="hybrid">Hybrid · Keywords and MiniLM</option>
            </select>
          </label>
          <div className="wide career-heading">
            <small>
              {mode === "keyword"
                ? "All keywords must appear together in one field."
                : "Local suggestions may miss terms or match negated claims. Verify the excerpt."}
            </small>
            <button type="submit" className="primary" disabled={!query.trim()}>
              <Search size={16} />
              Search
            </button>
          </div>
        </fieldset>
      </form>
      {error && (
        <p role="alert" className="career-error">
          {error}
        </p>
      )}
      {response?.fallback && (
        <p className="job-warning">
          Using keywords.{" "}
          {response.fallback === "busy"
            ? "The local model is busy."
            : response.fallback === "limit"
              ? "The search exceeded the local budget. Try one source."
              : "MiniLM is unavailable. Check the local model installation."}
        </p>
      )}
      <p role="status">
        {busy
          ? "Searching…"
          : response?.insufficient
            ? "No matching evidence. Try fewer keywords or a different source."
            : response
              ? `${response.results.length} ${response.results.length === 1 ? "result" : "results"} · ${response.mode === "lexical-v1" ? "Keywords" : response.mode === "hybrid" ? "Hybrid · MiniLM" : "Related meaning · MiniLM"}`
              : ""}
      </p>
      {response?.results.map((c) => (
        <article
          className="job-finding"
          key={[c.source, c.source_id, c.path, c.start].join("/")}
        >
          <div className="career-heading">
            <strong>{labels[c.source]}</strong>
            <small>Revision {c.revision}</small>
          </div>
          <h3>{c.label}</h3>
          <blockquote>{c.excerpt}</blockquote>
          {c.source === "job" && (
            <small>
              This describes the employer’s needs, not your qualifications.
            </small>
          )}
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
