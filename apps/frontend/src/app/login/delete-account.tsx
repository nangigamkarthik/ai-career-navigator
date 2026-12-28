"use client";

import { useState, useRef, type FormEvent } from "react";
import { ChevronDown, Trash2 } from "lucide-react";

type Props = {
  email: string;
  revision: number;
  disabled: boolean;
  remove: (password: string, revision: number) => Promise<string>;
};

export default function DeleteAccount({
  email,
  revision,
  disabled,
  remove,
}: Props) {
  const [confirmed, setConfirmed] = useState(false);
  const [error, setError] = useState("");
  const panel = useRef<HTMLDetailsElement>(null);
  const form = useRef<HTMLFormElement>(null);

  function clear() {
    form.current?.reset();
    setConfirmed(false);
    setError("");
  }
  function cancel() {
    if (!panel.current) return;
    panel.current.open = false;
    panel.current.querySelector("summary")?.focus();
    clear();
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (disabled || !confirmed) return;
    const password = event.currentTarget.elements.namedItem(
      "deletionPassword",
    ) as HTMLInputElement;
    const value = password.value;
    clear();
    const message = await remove(value, revision);
    if (panel.current?.open) setError(message);
  }
  return (
    <details
      ref={panel}
      className="account-export account-delete"
      onToggle={(event) => {
        if (!event.currentTarget.open) clear();
      }}
    >
      <summary>
        <Trash2 size={42} aria-hidden />
        <span>
          Delete account<small>Permanently remove your account and data</small>
        </span>
        <ChevronDown size={18} aria-hidden />
      </summary>
      <form ref={form} method="post" onSubmit={submit}>
        <p>
          <strong>Deleting {email}</strong> will sign you out on every device
          and remove your account, settings, exports, career profile and saved
          reviews. This cannot be undone.
        </p>
        <p>
          Download any export you want to keep first. Files already on your
          device will stay there.
        </p>
        <label htmlFor="deletionPassword">Password to confirm deletion</label>
        <div className="export-controls">
          <input
            id="deletionPassword"
            name="deletionPassword"
            type="password"
            required
            minLength={15}
            maxLength={128}
            autoComplete="current-password"
            disabled={disabled}
          />
        </div>
        <label className="delete-confirm">
          <input
            required
            type="checkbox"
            checked={confirmed}
            disabled={disabled}
            onChange={(e) => setConfirmed(e.target.checked)}
          />
          I understand that deleting my account is permanent.
        </label>
        {error && <p role="alert">{error}</p>}
        <div className="export-controls">
          <button type="button" disabled={disabled} onClick={cancel}>
            Cancel
          </button>
          <button
            className="delete-submit"
            type="submit"
            disabled={!confirmed || disabled}
          >
            Permanently delete account
          </button>
        </div>
      </form>
    </details>
  );
}
