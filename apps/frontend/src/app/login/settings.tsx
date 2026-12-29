"use client";

import { useState } from "react";
import {
  Check,
  LogOut,
  Monitor,
  Sun,
  Moon,
  Globe2,
  ShieldCheck,
} from "lucide-react";
import type { components } from "../../../../../packages/api-contracts/schema";
import Shell from "../shell";
import Landscape from "../landscape";
import AccountExport from "./account-export";
import CareerProfile from "./career";
import Resumes from "./resumes";
import Jobs from "./jobs";
import CareerPaths from "./paths";
import { ArrowRight } from "lucide-react";
import DeleteAccount from "./delete-account";

type Member = components["schemas"]["Member"];
type Preferences = Member["settings"];
type Patch = components["schemas"]["PreferencesPatch"];
type Props = {
  deleteAccount: (password: string, revision: number) => Promise<string>;
  access: () => string | undefined;
  member: Member;
  update: (patch?: Patch) => Promise<"ok" | "expired" | "conflict">;
  logout: () => Promise<void>;
  busy: boolean;
  error: string;
};

const themes = [
  ["system", "System", Monitor],
  ["light", "Light", Sun],
  ["dark", "Dark", Moon],
] as const;
const regions: Record<Preferences["locale"], string> = {
  en: "English (default)",
  "en-IN": "English (India)",
  "en-GB": "English (United Kingdom)",
  "en-US": "English (United States)",
};
const exampleDate = new Date(2026, 10, 25);

export default function AccountSettings({
  deleteAccount,
  access,
  member,
  update,
  logout,
  busy,
  error,
}: Props) {
  const [draft, setDraft] = useState<Member | null>(null);
  const [career, setCareer] = useState(false);
  const [resumes, setResumes] = useState(false);
  const [jobs, setJobs] = useState(false);
  const [paths, setPaths] = useState(false);
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const [failed, setFailed] = useState(false);
  const [stale, setStale] = useState(false);
  const { theme, locale } = (draft ?? member).settings;
  const changed =
    theme !== member.settings.theme || locale !== member.settings.locale;
  const conflict =
    stale || Boolean(draft && draft.revision !== member.revision);
  const disabled = pending || busy;
  function reset() {
    setDraft(null);
    setStale(false);
    setFailed(false);
    setNotice("");
  }
  function edit(change: Partial<Preferences>) {
    setDraft({ ...(draft ?? member), settings: { theme, locale, ...change } });
    setNotice("");
    setFailed(false);
  }
  async function save(reload = false) {
    if (disabled) return;
    const patch: Patch = { revision: draft?.revision ?? member.revision };
    if (theme !== member.settings.theme) patch.theme = theme;
    if (locale !== member.settings.locale) patch.locale = locale;
    setPending(true);
    setFailed(false);
    setNotice("");
    try {
      const result = await update(reload ? undefined : patch);
      if (result === "conflict") setStale(true);
      if (result === "ok") {
        reset();
        setNotice(reload ? "Latest settings loaded." : "Settings saved.");
      }
    } catch {
      setFailed(true);
    } finally {
      setPending(false);
    }
  }

  if (paths)
    return (
      <Shell register accountTheme={theme}>
        <CareerPaths
          access={access}
          back={() => setPaths(false)}
          profile={() => {
            setPaths(false);
            setCareer(true);
          }}
        />
      </Shell>
    );
  if (jobs)
    return (
      <Shell register accountTheme={theme}>
        <Jobs
          access={access}
          back={() => setJobs(false)}
          profile={() => {
            setJobs(false);
            setCareer(true);
          }}
        />
      </Shell>
    );
  if (resumes)
    return (
      <Shell register accountTheme={theme}>
        <Resumes
          access={access}
          back={() => setResumes(false)}
          manual={() => {
            setResumes(false);
            setCareer(true);
          }}
        />
      </Shell>
    );
  if (career)
    return (
      <Shell register accountTheme={theme}>
        <CareerProfile access={access} back={() => setCareer(false)} />
      </Shell>
    );
  return (
    <Shell register accountTheme={theme}>
      <main className="wrap preferences">
        <div className="profile-banner">
          <Landscape />
          <div className="profile-info">
            <div className="account-badge">
              <ShieldCheck size={16} /> Signed in
            </div>
            <h1>Account settings</h1>
            <p>{member.email}</p>
            <button
              className="career-link"
              type="button"
              disabled={disabled}
              onClick={() => setCareer(true)}
            >
              Career profile <ArrowRight size={16} />
            </button>
            <button
              type="button"
              className="career-link"
              disabled={disabled}
              onClick={() => setResumes(true)}
            >
              Resumes <ArrowRight size={16} />
            </button>
          </div>
        </div>
        <button
          className="jobs-entry"
          type="button"
          disabled={disabled}
          onClick={() => setJobs(true)}
        >
          Job matching <ArrowRight size={16} />
        </button>
        <button
          className="jobs-entry"
          type="button"
          disabled={disabled}
          onClick={() => setPaths(true)}
        >
          Career paths <ArrowRight size={16} />
        </button>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (changed && !conflict) void save();
          }}
        >
          <fieldset disabled={disabled}>
            <legend>Appearance</legend>
            <p>Preview a theme. System follows your device.</p>
            <div className="theme-options">
              {themes.map(([value, label, Icon]) => (
                <label className="theme-choice" key={value}>
                  <input
                    type="radio"
                    name="theme"
                    value={value}
                    checked={value === theme}
                    onChange={() => edit({ theme: value })}
                  />
                  <span
                    className={`mini-page ${value}-sample`}
                    aria-hidden="true"
                  >
                    <i />
                    <b />
                  </span>
                  <span className="choice-line">
                    <Icon size={16} />
                    {label}
                    {value === theme && (
                      <Check size={17} className="choice-check" />
                    )}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <div className="format-section">
            <div>
              <label htmlFor="locale">
                <Globe2 size={18} />
                Regional format
              </label>
              <p>Dates and numbers in English</p>
            </div>
            <div>
              <select
                id="locale"
                value={locale}
                disabled={disabled}
                onChange={(event) =>
                  edit({ locale: event.target.value as Preferences["locale"] })
                }
              >
                {Object.entries(regions).map(([code, label]) => (
                  <option value={code} key={code}>
                    {label}
                  </option>
                ))}
              </select>
              <p className="format-example" aria-live="polite">
                {new Intl.DateTimeFormat(locale).format(exampleDate)} ·{" "}
                {new Intl.NumberFormat(locale).format(1234567.89)}
              </p>
            </div>
          </div>
          {conflict && (
            <div role="alert" className="conflict">
              Settings changed in another tab. Load the latest version to
              replace your unsaved edits.
              <button
                type="button"
                disabled={disabled}
                onClick={() => void save(true)}
              >
                Load latest settings
              </button>
            </div>
          )}
          {failed && (
            <p role="alert">
              Couldn’t confirm your settings. Please try again.
            </p>
          )}
          {error && <p role="alert">{error}</p>}
          <div className="preference-actions">
            <span role="status">
              {pending
                ? "Working…"
                : notice ||
                  (changed && !conflict && !failed ? "Unsaved changes" : "")}
            </span>
            {changed && !conflict && (
              <button type="button" disabled={disabled} onClick={reset}>
                Discard
              </button>
            )}
            <button
              className="save-preferences"
              type="submit"
              disabled={!changed || conflict || disabled}
            >
              Save changes
            </button>
          </div>
        </form>
        <AccountExport access={access} disabled={disabled} />
        <DeleteAccount
          key={member.revision}
          disabled={disabled}
          email={member.email}
          revision={member.revision}
          remove={deleteAccount}
        />
        <button
          type="button"
          disabled={disabled}
          onClick={() => void logout()}
          className="account-logout"
        >
          <LogOut size={16} />
          Sign out
        </button>
      </main>
    </Shell>
  );
}
