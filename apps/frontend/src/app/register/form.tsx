"use client";
import { useState, type FormEvent } from "react";
import { ArrowRight, Check, Eye, EyeOff, LoaderCircle } from "lucide-react";
import Link from "next/link";
import createClient from "openapi-fetch";
import type { paths } from "../../../../../packages/api-contracts/schema";

type Issues = Partial<Record<"email" | "password" | "general", string>>;
const emailHint = "Enter a valid email address.";
const passwordHint = "Use 15 to 128 characters.";
const unavailable =
  "We couldn’t confirm registration. Check system status before trying again.";

export default function RegistrationForm() {
  const [pending, setPending] = useState(false);
  const [visible, setVisible] = useState(false);
  const [issues, setIssues] = useState<Issues>({});
  const [created, setCreated] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = event.currentTarget;
    const emailInput = form.elements.namedItem("email") as HTMLInputElement;
    const passwordInput = form.elements.namedItem(
      "password",
    ) as HTMLInputElement;
    const email = emailInput.value.trim();
    const password = passwordInput.value;
    const errors: Issues = {};
    if (!emailInput.validity.valid || !email) errors.email = emailHint;
    if (Array.from(password).length < 15 || Array.from(password).length > 128)
      errors.password = passwordHint;
    setIssues(errors);
    if (errors.email || errors.password) {
      (errors.email ? emailInput : passwordInput).focus();
      return;
    }
    setPending(true);
    setVisible(false);
    try {
      const client = createClient<paths>({
        baseUrl: window.location.origin,
        cache: "no-store",
      });
      const { response, data, error } = await client.POST(
        "/api/v1/auth/register",
        { body: { email, password }, signal: AbortSignal.timeout(12000) },
      );
      if (response.status === 201 && data?.email && data.id) {
        form.reset();
        setCreated(true);
      } else if (response.status === 409) {
        setIssues({
          email: "This email is unavailable. Try a different address.",
        });
      } else if (response.status === 422) {
        const invalid = error?.error.fields ?? [];
        setIssues(
          invalid.some((f) => f.path === "email")
            ? { email: emailHint }
            : { password: passwordHint },
        );
      } else if (response.status === 429) {
        setIssues({
          general: "Too many attempts. Wait a minute and try again.",
        });
      } else setIssues({ general: unavailable });
    } catch {
      setIssues({ general: unavailable });
    } finally {
      setPending(false);
    }
  }

  if (created)
    return (
      <section role="status">
        <span className="heroicon">
          <Check size={25} />
        </span>
        <h1>Account created</h1>
        <p>
          Your local account is ready. Sign in with the email and password you
          just used.
        </p>
        <Link className="submit" href="/login">
          Sign in <ArrowRight size={18} />
        </Link>
        <Link className="account-link" href="/">
          Return to system status
        </Link>
      </section>
    );

  return (
    <form
      method="post"
      action="/api/v1/auth/register"
      noValidate
      onSubmit={submit}
    >
      <h1>Create your account</h1>
      <p>Use a test email and a unique password.</p>
      <label htmlFor="email">Email address</label>
      <input
        id="email"
        name="email"
        type="email"
        required
        autoComplete="email"
        placeholder="you@example.com"
        readOnly={pending}
        aria-invalid={!!issues.email}
        aria-describedby={issues.email ? "email-error" : undefined}
        onChange={() =>
          setIssues({ ...issues, email: undefined, general: undefined })
        }
      />
      {issues.email && (
        <small id="email-error" role="alert">
          {issues.email}
        </small>
      )}
      <label htmlFor="password">Password</label>
      <div className="password">
        <input
          id="password"
          name="password"
          type={visible ? "text" : "password"}
          required
          autoComplete="new-password"
          placeholder="Enter a password"
          readOnly={pending}
          aria-invalid={!!issues.password}
          aria-describedby="password-help"
          onChange={() =>
            setIssues({ ...issues, password: undefined, general: undefined })
          }
        />
        <button
          type="button"
          aria-label={visible ? "Hide password" : "Show password"}
          disabled={pending}
          onClick={() => setVisible(!visible)}
        >
          {visible ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </div>
      <small id="password-help" role={issues.password ? "alert" : undefined}>
        {issues.password ?? passwordHint}
      </small>
      {issues.general && <small role="alert">{issues.general}</small>}
      <button className="submit" type="submit" disabled={pending}>
        {pending ? (
          <>
            Creating account… <LoaderCircle className="spin" size={18} />
          </>
        ) : (
          <>
            Create account <ArrowRight size={18} />
          </>
        )}
      </button>
      <Link className="account-link" href="/login">
        Already registered? Sign in
      </Link>
    </form>
  );
}
