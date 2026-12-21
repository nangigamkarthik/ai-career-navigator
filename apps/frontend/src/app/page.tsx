"use client";

import { useEffect, useRef, useState } from "react";
import {
  Activity,
  Check,
  ChevronDown,
  CircleAlert,
  Clock3,
  Database,
  Layers3,
  Laptop,
  Moon,
  RefreshCw,
  Server,
  Sun,
} from "lucide-react";
import { check, type Health } from "./status";
import Landscape from "./landscape";

const overview: Record<Health, [string, string]> = {
  loading: ["Checking systems", "Contacting your local services…"],
  ready: ["All systems operational", "All three checks passed."],
  offline: [
    "API unreachable",
    "Check that the API is running, then try again.",
  ],
  unknown: [
    "Readiness unavailable",
    "The API is online, but the readiness check failed.",
  ],
  databaseDown: [
    "Database unavailable",
    "Check your PostgreSQL service, then try again.",
  ],
  schemaBehind: [
    "Schema needs attention",
    "Verify the latest database migration, then try again.",
  ],
};
const services = [
  {
    icon: Server,
    name: "Application API",
    description: "FastAPI",
    detail: "The API answers a liveness request without querying the database.",
    endpoint: "GET /api/v1/health/live",
  },
  {
    icon: Database,
    name: "Database",
    description: "PostgreSQL",
    detail:
      "The API opens a database session and runs a small SQL query to verify connectivity.",
    endpoint: "GET /api/v1/health/ready",
  },
  {
    icon: Layers3,
    name: "Database schema",
    description: "Alembic",
    detail:
      "The installed migration must match the latest revision bundled with the API.",
    endpoint: "GET /api/v1/health/ready",
  },
] as const;

const results: Record<Health, string[]> = {
  ready: ["Operational", "Connected", "Up to date"],
  offline: ["Unreachable", "Unknown", "Unknown"],
  unknown: ["Operational", "Unknown", "Unknown"],
  loading: ["Checking", "Checking", "Checking"],
  databaseDown: ["Operational", "Unavailable", "Skipped"],
  schemaBehind: ["Operational", "Connected", "Out of date"],
};

export default function StatusPage() {
  const [phase, setPhase] = useState<Health>("loading");
  const [time, setTime] = useState("");
  const [dark, setDark] = useState(false);
  const current = useRef<AbortController | null>(null);
  const busy = phase === "loading";
  const healthy = phase === "ready";

  async function refresh() {
    current.current?.abort();
    const attempt = new AbortController();
    current.current = attempt;
    setPhase("loading");
    let result: Health;
    try {
      result = await check(
        AbortSignal.any([attempt.signal, AbortSignal.timeout(5000)]),
      );
    } catch {
      result = "offline";
    }
    if (attempt.signal.aborted) return;
    setPhase(result);
    setTime(
      new Date().toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
        second: "2-digit",
      }),
    );
  }

  useEffect(() => {
    const init = window.setTimeout(() => {
      setDark(localStorage.getItem("theme") === "dark");
      void refresh();
    }, 0);
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh();
    }, 60000);
    return () => {
      window.clearTimeout(init);
      window.clearInterval(timer);
      current.current?.abort();
    };
  }, []);

  const HeroIcon = healthy ? Check : busy ? Activity : CircleAlert;

  return (
    <div className={dark ? "screen dark" : "screen"}>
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
            <span className="environment">
              <Laptop size={16} />
              Local environment
            </span>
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
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="heading flex items-center justify-between gap-3">
          <h1>System status</h1>
          <button
            className="refresh"
            aria-disabled={busy}
            onClick={() => {
              if (!busy) void refresh();
            }}
          >
            <RefreshCw size={16} className={busy ? "spin" : ""} />
            {busy ? "Checking" : healthy ? "Refresh" : "Retry"}
          </button>
        </div>
        <section
          aria-live="polite"
          aria-atomic="true"
          className={"hero " + (healthy || busy ? "" : "warning")}
        >
          <Landscape />
          <div className="message">
            <div className="heroicon">
              <HeroIcon size={25} strokeWidth={2.8} />
            </div>
            <h2>{overview[phase][0]}</h2>
            {!healthy && <p>{overview[phase][1]}</p>}
            <div className="stamp">
              <Clock3 size={15} />
              {time ? "Last checked at " + time : "Checking now"}
            </div>
          </div>
        </section>
        <div className="sectiontitle flex justify-between items-center">
          <h2>Service checks</h2>
          <span>
            <Activity size={15} />
            Auto-refresh every 60s
          </span>
        </div>
        <div className="list">
          {services.map(
            ({ icon: Icon, name, description, detail, endpoint }, i) => {
              const label = results[phase][i];
              const state =
                label === results.ready[i]
                  ? "good"
                  : ["Checking", "Skipped", "Unknown"].includes(label)
                    ? "idle"
                    : "bad";
              return (
                <details key={name}>
                  <summary>
                    <span className={"tile color" + i}>
                      <Icon size={22} strokeWidth={1.8} />
                    </span>
                    <span className="names">
                      <strong>{name}</strong>
                      <small>{description}</small>
                    </span>
                    <span className={"badge " + state}>{label}</span>
                    <ChevronDown className="chevron" size={18} />
                  </summary>
                  <div className="info">
                    <p>{detail}</p>
                    <code>{endpoint}</code>
                  </div>
                </details>
              );
            },
          )}
        </div>
      </main>
    </div>
  );
}
