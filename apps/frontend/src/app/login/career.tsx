"use client";

import { useEffect, useState, useEffectEvent, type FormEvent } from "react";
import {
  ArrowLeft,
  CheckCheck,
  CheckCircle2,
  Pencil,
  Plus,
  UserRound,
  ClipboardCheck,
} from "lucide-react";
import createClient from "openapi-fetch";
import type { paths } from "../../../../../packages/api-contracts/schema";
import {
  EntryFields,
  FactText,
  parseEntry,
  planning,
  sections,
  type Fact,
  type Skill,
  type Kind,
  type Profile,
} from "./career-fields";
import Landscape from "../landscape";

const api = createClient<paths>({ cache: "no-store", credentials: "omit" });
type Section = Kind | "basics" | "review";
type Mode = "list" | "create" | "edit" | "remove";
const labels = {
  roles: "Target roles",
  interests: "Interests",
  locations: "Preferred locations",
};
const keys = Object.keys(labels) as (keyof typeof labels)[];
const kinds = Object.keys(sections) as Kind[];
const messages: Record<string, string> = {
  stale_profile:
    "Your profile changed in another tab. Reload to replace your draft with the latest version.",
  duplicate_skill: "This skill is already saved. Edit its rating instead.",
  profile_full:
    "You have reached the 100-entry limit. Remove an entry to add another.",
  planning_only: "Proposed projects stay in planning.",
  fact_missing: "This entry is unavailable. Reload your profile.",
  invalid_fact:
    "Check required fields, dates and URLs. Use HTTP or HTTPS without credentials.",
  invalid_profile:
    "Check your entries and dates. Use distinct preferences, up to 12 per field.",
};
type Result = { response: Response; error?: { error: { code: string } } };
class RequestFailed extends Error {}
function check(result: Result) {
  if (result.response.ok) return;
  throw new RequestFailed(
    result.response.status === 401
      ? "Your session ended. Sign in again."
      : (result.error?.error?.code ?? "offline"),
  );
}

export default function CareerProfile({
  access,
  back,
}: {
  access: () => string | undefined;
  back: () => void;
}) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [catalog, setCatalog] = useState<Skill[]>([]);
  const [section, setSection] = useState<Section>("basics");
  const [mode, setMode] = useState<Mode>("list");
  const [entry, setEntry] = useState<Fact>();
  const [busy, setBusy] = useState(true);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const facts = profile?.facts ?? [];
  const reviewing = section === "review";
  const basic = section === "basics";
  const kind: Kind = basic || reviewing ? "skills" : section;
  const entries = facts.filter((f) => f.collection === kind);
  const [, singular, Icon] = sections[kind];
  const locked = busy || mode !== "list";
  const stale =
    error === "stale_profile" ||
    error === "fact_missing" ||
    error === "unknown";
  const auth = () => ({
    headers: { Authorization: "Bearer " + access() },
    signal: AbortSignal.timeout(12000),
  });

  function navigate(next: Section, view: Mode = "list", fact?: Fact) {
    setSection(next);
    setMode(view);
    setEntry(fact);
    setError("");
    setNotice("");
    setSelected([]);
  }
  async function reload(initial = false) {
    setBusy(true);
    setError("");
    try {
      const [current, skills] = await Promise.all([
        api.GET("/api/v1/profile", auth()),
        api.GET("/api/v1/skills", {
          ...auth(),
          params: { query: { limit: 100 } },
        }),
      ]);
      check(current);
      check(skills);
      if (!current.data || !skills.data) throw Error();
      setProfile(current.data);
      setCatalog(skills.data.items);
      navigate(initial ? "basics" : section);
      if (!initial) setNotice("Latest profile loaded.");
    } catch (e) {
      setError(e instanceof RequestFailed ? e.message : "offline");
    } finally {
      setBusy(false);
    }
  }
  const start = useEffectEvent(() => void reload(true));
  useEffect(() => {
    const id = window.setTimeout(() => start(), 0);
    return () => window.clearTimeout(id);
  }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile || busy || stale) return;
    const body = new FormData(event.currentTarget);
    const text = (name: string) => String(body.get(name) ?? "").trim();
    const list = (name: string) =>
      text(name)
        .split(",")
        .map((v) => v.trim())
        .filter(Boolean);
    const revision = profile.revision;
    const header = { "If-Match": `"${revision}"` };
    setBusy(true);
    setNotice("");
    setError("");
    try {
      let message = "Entry saved. Review it when you’re ready.";
      if (basic) {
        const result = await api.PUT("/api/v1/profile", {
          ...auth(),
          body: {
            display_name: text("display_name"),
            summary: text("summary"),
            roles: list("roles"),
            interests: list("interests"),
            locations: list("locations"),
            revision,
          },
        });
        check(result);
        if (!result.data) throw Error();
        setProfile(result.data);
        navigate("basics");
        setNotice("Profile saved.");
        return;
      } else if (reviewing) {
        const result = await api.POST("/api/v1/profile/confirm", {
          ...auth(),
          body: { revision, fact_ids: selected },
        });
        check(result);
        message = `Review ${result.data?.number} saved. Confirmed ${selected.length} ${selected.length === 1 ? "entry" : "entries"}.`;
      } else if (mode === "remove" && entry) {
        const result = await api.DELETE("/api/v1/profile/{collection}/{id}", {
          ...auth(),
          params: { path: { collection: kind, id: entry.id }, header },
        });
        check(result);
        message = "Entry removed.";
      } else {
        let data: Fact["data"];
        try {
          data = parseEntry(kind, body);
        } catch {
          setError("End date must be on or after the start date.");
          return;
        }
        const result = entry
          ? await api.PATCH("/api/v1/profile/{collection}/{id}", {
              ...auth(),
              params: { path: { collection: kind, id: entry.id } },
              body: { revision, ...data },
            })
          : await api.POST("/api/v1/profile/{collection}", {
              ...auth(),
              params: { path: { collection: kind }, header },
              body: data,
            });
        check(result);
      }
      const updated = await api.GET("/api/v1/profile", auth());
      if (!updated.data) throw Error();
      setProfile(updated.data);
      navigate(section);
      setNotice(message);
    } catch (e) {
      setError(
        e instanceof RequestFailed && e.message !== "offline"
          ? e.message
          : "unknown",
      );
    } finally {
      setBusy(false);
    }
  }
  const status = (
    <>
      {notice && (
        <div className="career-message" role="status">
          <CheckCircle2 size={17} />
          {notice}
        </div>
      )}
      {error && (
        <div className="career-error" role="alert">
          {messages[error] ??
            (error === "offline"
              ? "Couldn’t load the profile. Please retry."
              : error === "unknown"
                ? "We couldn’t verify the save. Reload to check before trying again."
                : error)}
          {(stale || error === "offline") && (
            <button type="button" disabled={busy} onClick={() => void reload()}>
              Reload profile
            </button>
          )}
        </div>
      )}
    </>
  );
  const actions = (label: string, canCancel = true, disabled = false) => (
    <div className="career-actions">
      {canCancel && (
        <button type="button" onClick={() => navigate(section)} disabled={busy}>
          Cancel
        </button>
      )}
      <button
        className={mode === "remove" ? "danger" : "primary"}
        type="submit"
        disabled={busy || stale || disabled}
      >
        {busy ? "Saving…" : label}
      </button>
    </div>
  );
  const count = facts.filter((f) => f.confirmed_at).length;
  const hero = (
    <div className="profile-banner">
      <Landscape />
      <div className="profile-info">
        <div className="account-badge">
          <UserRound size={16} /> Private workspace
        </div>
        <h1>Career profile</h1>
        <p>
          {profile?.id
            ? `${count} of ${facts.length} entries confirmed`
            : "Start with your goals, then add your experience."}
        </p>
      </div>
    </div>
  );
  return (
    <main className="wrap career">
      <button
        className="career-back"
        type="button"
        onClick={back}
        disabled={locked && !!profile}
      >
        <ArrowLeft size={16} />
        Account settings
      </button>
      {hero}
      {!profile ? (
        <div className="career-panel">
          {busy ? <p role="status">Loading profile…</p> : status}
        </div>
      ) : (
        <div className="career-layout">
          <nav aria-label="Profile sections">
            <button
              aria-current={basic ? "page" : undefined}
              disabled={locked}
              onClick={() => navigate("basics")}
            >
              <UserRound size={17} />
              Overview
            </button>
            {kinds.map((key) => {
              const [label, , Symbol] = sections[key];
              return (
                <button
                  key={key}
                  aria-current={section === key ? "page" : undefined}
                  disabled={!profile.id || locked}
                  onClick={() => navigate(key)}
                >
                  <Symbol size={17} />
                  {label}
                  <span>
                    {facts.filter((f) => f.collection === key).length}
                  </span>
                </button>
              );
            })}
            <button
              aria-current={reviewing ? "page" : undefined}
              disabled={!profile.id || locked}
              onClick={() => navigate("review")}
            >
              <ClipboardCheck size={17} />
              Review
            </button>
          </nav>
          <section className="career-panel">
            {basic ? (
              <>
                {!profile.id || mode === "edit" ? (
                  <form onSubmit={save}>
                    <h2>
                      {profile.id ? "Edit overview" : "Build your profile"}
                    </h2>
                    <p>
                      Only your display name is required. Separate multiple
                      preferences with commas.
                    </p>
                    <fieldset className="career-fields" disabled={busy}>
                      <label className="wide">
                        Display name
                        <input
                          name="display_name"
                          required
                          maxLength={160}
                          defaultValue={profile.display_name}
                          placeholder="Your name"
                        />
                      </label>
                      <label className="wide">
                        Summary
                        <textarea
                          name="summary"
                          maxLength={4000}
                          rows={3}
                          defaultValue={profile.summary}
                          placeholder="What are you working on or learning?"
                        />
                      </label>
                      {keys.map((key) => (
                        <label
                          key={key}
                          className={key === "roles" ? "wide" : ""}
                        >
                          {labels[key]}
                          <input
                            name={key}
                            defaultValue={profile[key].join(", ")}
                            placeholder={
                              key === "roles"
                                ? "Backend developer, Data analyst"
                                : key === "interests"
                                  ? "APIs, Analytics"
                                  : "Remote, Pune"
                            }
                          />
                        </label>
                      ))}
                    </fieldset>
                    {status}
                    {actions("Save profile", !!profile.id)}
                  </form>
                ) : (
                  <>
                    <div className="career-heading">
                      <h2>{profile.display_name}</h2>
                      <button onClick={() => navigate("basics", "edit")}>
                        <Pencil size={14} />
                        Edit overview
                      </button>
                    </div>
                    {profile.summary && (
                      <p className="bio">{profile.summary}</p>
                    )}
                    {keys.map((key) => (
                      <div className="career-tags" key={key}>
                        <h3>{labels[key]}</h3>
                        {profile[key].length ? (
                          profile[key].map((value) => (
                            <span key={value}>{value}</span>
                          ))
                        ) : (
                          <p>None added</p>
                        )}
                      </div>
                    ))}
                    {status}
                    <div className="career-actions">
                      <button
                        className="primary"
                        onClick={() => navigate("skills")}
                      >
                        Manage skills
                      </button>
                    </div>
                  </>
                )}
              </>
            ) : reviewing ? (
              <form onSubmit={save}>
                <h2>Review your entries</h2>
                <p>
                  Select the claims you can support. Each review saves a
                  separate copy of just your selection. Proposed projects stay
                  in planning.
                </p>
                {profile.latest_snapshot && (
                  <p className="review-number">
                    Latest saved review · {profile.latest_snapshot}
                  </p>
                )}
                {!facts.length && <p>Add an entry before reviewing.</p>}
                {facts.map((f) => (
                  <label key={f.id} className="career-entry check-entry">
                    <input
                      type="checkbox"
                      disabled={planning(f) || busy}
                      checked={selected.includes(f.id)}
                      onChange={(event) => {
                        setNotice("");
                        setSelected(
                          event.target.checked
                            ? [...selected, f.id]
                            : selected.filter((id) => id !== f.id),
                        );
                      }}
                    />
                    <div>
                      <small>
                        {sections[f.collection][0]} ·{" "}
                        {planning(f)
                          ? "Planning only"
                          : f.confirmed_at
                            ? "Confirmed"
                            : "Awaiting review"}
                      </small>
                      <FactText fact={f} catalog={catalog} />
                    </div>
                  </label>
                ))}
                {status}
                {actions(
                  "Confirm selected (" + selected.length + ")",
                  false,
                  !selected.length,
                )}
              </form>
            ) : mode !== "list" ? (
              <form onSubmit={save}>
                <h2>
                  {mode === "remove" ? "Remove" : entry ? "Edit" : "Add"}{" "}
                  {singular}
                </h2>
                {mode === "remove" && entry ? (
                  <>
                    <div className="career-entry">
                      <FactText fact={entry} catalog={catalog} />
                    </div>
                    <p>
                      Removing this entry also removes saved reviews containing
                      it and dependent resume versions. Applications keep their
                      history but lose links to those versions. This cannot be
                      undone.
                    </p>
                  </>
                ) : (
                  <>
                    <p>
                      {entry
                        ? "Saving an edit clears its confirmation."
                        : kind === "projects"
                          ? "Keep proposed work separate from ongoing or completed work."
                          : kind === "experiences"
                            ? "Leave the end date empty for a current role."
                            : "Save an entry now and confirm it in Review."}
                    </p>
                    <fieldset disabled={busy} className="career-fields">
                      <EntryFields
                        kind={kind}
                        entry={entry}
                        catalog={catalog}
                      />
                    </fieldset>
                  </>
                )}
                {status}
                {actions(
                  mode === "remove" ? "Remove permanently" : "Save " + singular,
                )}
              </form>
            ) : (
              <>
                <div className="career-heading">
                  <h2>{sections[kind][0]}</h2>
                  <button
                    className="primary"
                    onClick={() => navigate(kind, "create")}
                  >
                    <Plus size={16} />
                    Add {singular}
                  </button>
                </div>
                {status}
                {!entries.length ? (
                  <div className="career-empty">
                    <Icon size={32} />
                    <h3>No entries yet</h3>
                    <p>
                      {kind === "skills"
                        ? "Choose a technical or soft skill from the catalog."
                        : "Add your first entry, then review it before using it as evidence."}
                    </p>
                  </div>
                ) : (
                  entries.map((f) => (
                    <article key={f.id} className="career-entry">
                      <small>
                        {planning(f)
                          ? "Planning only"
                          : f.confirmed_at
                            ? "Confirmed"
                            : "Awaiting review"}
                      </small>
                      <FactText fact={f} catalog={catalog} />
                      <div className="career-actions">
                        <button onClick={() => navigate(kind, "edit", f)}>
                          Edit
                        </button>
                        <button onClick={() => navigate(kind, "remove", f)}>
                          Remove
                        </button>
                      </div>
                    </article>
                  ))
                )}
                {entries.length > 0 && (
                  <div className="career-actions">
                    <button onClick={() => navigate("review")}>
                      <CheckCheck size={16} />
                      Review entries
                    </button>
                  </div>
                )}
              </>
            )}
          </section>
        </div>
      )}
    </main>
  );
}
