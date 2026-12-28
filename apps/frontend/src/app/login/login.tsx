"use client";

import {
  useEffect,
  useEffectEvent,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { ArrowRight, Eye, EyeOff } from "lucide-react";
import Shell from "../shell";
import AccountSettings from "./settings";
import Link from "next/link";
import createClient from "openapi-fetch";
import type {
  paths,
  components,
} from "../../../../../packages/api-contracts/schema";

type Grant = components["schemas"]["Grant"];
type Member = components["schemas"]["Member"];
const api = createClient<paths>({
  cache: "no-store",
  credentials: "same-origin",
});
const channelName = "career-navigator-session";
const unavailable = "We couldn’t reach your account. Please try again.";
const expired = "Your session has ended. Please sign in again.";
const deadline = () => AbortSignal.timeout(12000);

function locked<T>(action: () => Promise<T>) {
  if (!navigator.locks) throw Error("Browser session controls unavailable");
  return navigator.locks.request(channelName, action);
}

async function readAccount(grant: Grant) {
  const { data } = await api.GET("/api/v1/me", {
    headers: { Authorization: "Bearer " + grant.access_token },
    signal: deadline(),
  });
  if (!data) throw Error("Account unavailable");
  return data;
}

export default function Login({ welcome }: { welcome: React.ReactNode }) {
  const [member, setMember] = useState<Member | null>(null);
  const [busy, setBusy] = useState(true);
  const [checking, setChecking] = useState(true);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState("");
  const [visible, setVisible] = useState(false);
  const current = useRef<Grant | null>(null);
  const channel = useRef<BroadcastChannel | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const generation = useRef(0);

  function clear() {
    current.current = null;
    window.clearTimeout(timer.current);
    setMember(null);
  }
  async function accept(grant: Grant, version: number) {
    const user = await readAccount(grant);
    if (generation.current !== version) return;
    setMember(user);
    current.current = grant;
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(
      () => void restore(),
      Math.max(1000, (grant.expires_in - 30) * 1000),
    );
  }
  async function restore() {
    const version = ++generation.current;
    try {
      await locked(async () => {
        if (version !== generation.current) return;
        const bootstrap = await api.GET("/api/v1/auth/csrf", {
          signal: deadline(),
        });
        if (!bootstrap.data) {
          if (bootstrap.response.status === 401) {
            if (version === generation.current) {
              if (current.current) setError(expired);
              clear();
            }
            return;
          }
          throw Error("No session check");
        }
        const result = await api.POST("/api/v1/auth/refresh", {
          headers: { "X-CSRF-Token": bootstrap.data.csrf_token },
          signal: deadline(),
        });
        if (result.data) await accept(result.data, version);
        else if (version === generation.current) {
          clear();
          setError(result.response.status === 401 ? expired : unavailable);
        }
      });
    } catch {
      if (version === generation.current) {
        clear();
        setError(unavailable);
      }
    } finally {
      if (version === generation.current) {
        setChecking(false);
        setBusy(false);
      }
    }
  }

  const resumeSession = useEffectEvent(() => void restore());
  const cancelPending = useEffectEvent(() => {
    generation.current++;
    window.clearTimeout(timer.current);
  });
  useEffect(() => {
    const events = new BroadcastChannel(channelName);
    channel.current = events;
    events.onmessage = () => {
      setDeleting(false);
      generation.current++;
      clear();
      setError("Your session changed in another tab. Reload to check it.");
      setBusy(false);
      setChecking(false);
    };
    const initial = window.setTimeout(() => resumeSession(), 0);
    const resume = (event: PageTransitionEvent) => {
      if (event.persisted) resumeSession();
    };
    window.addEventListener("pageshow", resume);
    return () => {
      cancelPending();
      window.clearTimeout(initial);
      window.removeEventListener("pageshow", resume);
      events.close();
    };
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    setDeleting(false);
    const fields = new FormData(form);
    const email = String(fields.get("email")).trim(),
      password = String(fields.get("password"));
    const version = ++generation.current;
    setVisible(false);
    setBusy(true);
    setError("");
    try {
      await locked(async () => {
        if (version !== generation.current) return;
        const result = await api.POST("/api/v1/auth/login", {
          body: { email, password },
          signal: deadline(),
        });
        if (version !== generation.current) return;
        if (!result.data) {
          setError(
            [401, 422].includes(result.response.status)
              ? "Email or password is incorrect."
              : result.response.status === 429
                ? "Too many attempts. Try again in a minute."
                : unavailable,
          );
          const input = form.elements.namedItem("password") as HTMLInputElement;
          input.value = "";
          input.focus();
          return;
        }
        form.reset();
        channel.current?.postMessage("changed");
        await accept(result.data, version);
      });
    } catch {
      if (version === generation.current) setError(unavailable);
    } finally {
      if (version === generation.current) setBusy(false);
    }
  }

  async function logout() {
    const token = current.current?.csrf_token;
    if (!token || busy) return;
    const version = ++generation.current;
    setBusy(true);
    setError("");
    window.clearTimeout(timer.current);
    try {
      await locked(async () => {
        if (version !== generation.current) return;
        const result = await api.POST("/api/v1/auth/logout", {
          headers: { "X-CSRF-Token": token },
          signal: deadline(),
        });
        if (![204, 401].includes(result.response.status))
          throw Error("Sign out failed");
        clear();
        channel.current?.postMessage("changed");
      });
    } catch {
      setError(
        "Sign-out couldn’t be confirmed. Try again before leaving this device.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function deleteAccount(password: string, revision: number) {
    if (busy) return "Wait for the current request to finish.";
    setBusy(true);
    try {
      return await locked(async () => {
        const grant = current.current;
        if (!grant || !member) return expired;
        const result = await api.DELETE("/api/v1/me", {
          headers: { Authorization: "Bearer " + grant.access_token },
          params: { header: { "If-Match": `"${revision}"` } },
          body: { password, confirm: true },
          signal: deadline(),
        });
        if (current.current !== grant) return expired;
        if (
          result.response.status === 202 &&
          result.data?.status === "deleting"
        ) {
          generation.current++;
          clear();
          setError("");
          setDeleting(true);
          channel.current?.postMessage("changed");
          return "";
        }
        if (result.response.status === 401)
          return "Check your password. If your session expired, reload and sign in again.";
        if (result.response.status === 409)
          return "Your settings changed. Reload and review them before confirming again.";
        if (result.response.status === 429)
          return "Too many attempts. Wait a minute before trying again.";
        if (result.response.status < 500)
          return "Check the details and confirm deletion again.";
        throw Error("Unknown outcome");
      });
    } catch {
      return "We couldn’t confirm whether deletion started. Reload to check your session before taking further action.";
    } finally {
      setBusy(false);
    }
  }

  async function update(patch?: components["schemas"]["PreferencesPatch"]) {
    return locked(async () => {
      const grant = current.current;
      if (!grant) return "expired" as const;
      const options = {
        headers: { Authorization: "Bearer " + grant.access_token },
        signal: deadline(),
      };
      const result = patch
        ? await api.PATCH("/api/v1/me", { ...options, body: patch })
        : await api.GET("/api/v1/me", options);
      if (current.current !== grant) return "expired" as const;
      if (result.response.status === 401) {
        clear();
        setError(expired);
        return "expired" as const;
      }
      if (result.response.status === 409) return "conflict" as const;
      if (!result.data || result.data.id !== member?.id)
        throw Error("Settings unavailable");
      setMember(result.data);
      return "ok" as const;
    });
  }

  if (member)
    return (
      <AccountSettings
        key={member.id}
        access={() => current.current?.access_token}
        member={member}
        update={update}
        deleteAccount={deleteAccount}
        logout={logout}
        busy={busy}
        error={error}
      />
    );
  return (
    <Shell register>
      <main className="wrap signup">
        {welcome}
        <div className="form-area">
          {checking ? (
            <section role="status">
              <h1>Checking your session…</h1>
            </section>
          ) : (
            <form method="post" action="/api/v1/auth/login" onSubmit={submit}>
              <h1>Welcome back</h1>
              {deleting && (
                <p role="status" className="deletion-notice">
                  Account deletion requested. All sessions are signed out.
                  Cleanup will continue in the background.
                </p>
              )}
              <p>Sign in to your local account.</p>
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                name="email"
                type="email"
                placeholder="you@example.com"
                autoComplete="username"
                readOnly={busy}
                required
              />
              <label htmlFor="password">Password</label>
              <div className="password">
                <input
                  id="password"
                  name="password"
                  type={visible ? "text" : "password"}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  readOnly={busy}
                  required
                />
                <button
                  type="button"
                  disabled={busy}
                  aria-label={visible ? "Hide password" : "Show password"}
                  onClick={() => setVisible(!visible)}
                >
                  {visible ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
              {error && <small role="alert">{error}</small>}
              <button className="submit" type="submit" disabled={busy}>
                {busy ? "Signing in…" : "Sign in"}
                <ArrowRight size={18} />
              </button>
              <Link className="account-link" href="/register">
                Create an account
              </Link>
            </form>
          )}
        </div>
      </main>
    </Shell>
  );
}
