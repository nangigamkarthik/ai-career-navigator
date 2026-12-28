"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { Laptop, Sun, Moon } from "lucide-react";

export default function Shell({
  children,
  register = false,
  accountTheme,
}: {
  children: React.ReactNode;
  register?: boolean;
  accountTheme?: "system" | "light" | "dark";
}) {
  const [dark, setDark] = useState(false);
  const [systemDark, setSystemDark] = useState(false);
  useEffect(() => {
    if (accountTheme !== "system") return;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => setSystemDark(media.matches);
    const id = window.setTimeout(sync, 0);
    media.addEventListener("change", sync);
    return () => {
      window.clearTimeout(id);
      media.removeEventListener("change", sync);
    };
  }, [accountTheme]);
  useEffect(() => {
    const id = window.setTimeout(
      () => setDark(localStorage.getItem("theme") === "dark"),
      0,
    );
    return () => window.clearTimeout(id);
  }, []);
  const useDark =
    accountTheme === "system"
      ? systemDark
      : accountTheme
        ? accountTheme === "dark"
        : dark;
  return (
    <div className={useDark ? "screen dark" : "screen"}>
      <header>
        <div className="wrap flex items-center justify-between">
          <div className="brand flex items-center">
            <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true">
              <rect width="36" height="36" rx="11" fill="#136f5a" />
              <path d="M7 26 17 7l4.7 8.6-3.1 5.8-1.7-3L13 26Z" fill="white" />
              <path d="m18.5 26 7.3-14 3.5 6.2-4.2 7.8Z" fill="#a7ebbd" />
            </svg>
            Career Navigator
          </div>
          <div className="flex items-center gap-4">
            {!register && (
              <Link className="nav-link" href="/login">
                Sign in
              </Link>
            )}
            <Link className="nav-link" href={register ? "/" : "/register"}>
              {register ? "System status" : "Register"}
            </Link>
            <span className="environment">
              <Laptop size={16} />
              Local environment
            </span>
            {!accountTheme && (
              <button
                className="theme"
                aria-label={dark ? "Use light theme" : "Use dark theme"}
                onClick={() => {
                  localStorage.setItem("theme", dark ? "light" : "dark");
                  setDark(!dark);
                }}
              >
                {dark ? <Sun size={19} /> : <Moon size={19} />}
              </button>
            )}
          </div>
        </div>
      </header>
      {children}
    </div>
  );
}
