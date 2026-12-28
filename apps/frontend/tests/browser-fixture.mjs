// Run from apps/frontend after a production build. Only synthetic addresses enter memory.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as delay } from "node:timers/promises";
import probes from "../../../packages/api-contracts/probes.json" with { type: "json" };

const accounts = new Set();
const preferences = new Map();
const profiles = new Map();
const skill = {
  id: crypto.randomUUID(),
  canonical_name: "PostgreSQL",
  category: "technical",
  aliases: ["postgres"],
};
// Transport fixture only. Real password checks run in the API suite.
let active;
const setRefresh = (response, value) => {
  response.setHeader(
    "set-cookie",
    `navigator_refresh=${value}; HttpOnly; Path=/api/v1/auth; SameSite=strict; Max-Age=${value ? 1209600 : 0}`,
  );
};
let reachedFixture = false;
const api = createServer(async (request, response) => {
  function send(status, body) {
    response.writeHead(status, { "Content-Type": "application/json" });
    response.end(JSON.stringify(body));
  }
  if (request.url === "/api/v1/health/ready") {
    reachedFixture = true;
    return send(200, probes.ready);
  }
  if (request.url === "/api/v1/health/live") return send(200, probes.live);
  if (
    request.url.startsWith("/api/v1/profile") ||
    request.url.startsWith("/api/v1/skills")
  ) {
    if (
      !active ||
      request.headers.authorization !== "Bearer " + active.access_token
    )
      return send(401, {});
    if (request.url.startsWith("/api/v1/skills"))
      return send(200, { items: [skill] });
    const profile = profiles.get(active.email) ?? {
      revision: 0,
      display_name: "",
      roles: [],
      locations: [],
      interests: [],
      summary: "",
      facts: [],
    };
    if (request.method === "GET") return send(200, profile);
    const [collection, id] = request.url.split("/").slice(4);
    let body = "";
    for await (const chunk of request) body += chunk;
    const { revision, ...data } = JSON.parse(body || "{}");
    if (
      (revision ??
        Number(JSON.parse(request.headers["if-match"] ?? "null"))) !==
      profile.revision
    )
      return send(409, { error: { code: "stale_profile" } });
    profile.revision++;
    if (request.method === "PUT") {
      Object.assign(profile, data, { id: active.id });
      profiles.set(active.email, profile);
      return send(200, profile);
    }
    if (collection === "confirm") {
      const facts = profile.facts.filter((f) => data.fact_ids.includes(f.id));
      for (const fact of facts) fact.confirmed_at = new Date().toISOString();
      profile.latest_snapshot = (profile.latest_snapshot ?? 0) + 1;
      return send(201, { number: profile.latest_snapshot, facts });
    }
    if (request.method === "DELETE") {
      profile.facts = profile.facts.filter((f) => f.id !== id);
      response.writeHead(204);
      return response.end();
    }
    const fact = {
      collection,
      data,
      id: id ?? crypto.randomUUID(),
      confirmed_at: null,
      revision: profile.revision,
    };
    profile.facts = [...profile.facts.filter((f) => f.id !== id), fact];
    return send(id ? 200 : 201, fact);
  }
  if (
    request.url === "/api/v1/me" ||
    request.url === "/api/v1/me/export" ||
    request.url.startsWith("/api/v1/background-jobs/") ||
    request.url.startsWith("/api/v1/downloads/")
  ) {
    if (
      !active ||
      request.headers.authorization !== "Bearer " + active.access_token
    )
      return send(401, {});
    const saved = preferences.get(active.email) ?? {
      revision: 1,
      settings: { theme: "system", locale: "en" },
    };
    if (request.url === "/api/v1/me/export") {
      if (!request.headers["idempotency-key"]) return send(422, {});
      active.job = {
        id: crypto.randomUUID(),
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      };
      return send(202, { ...active.job, status: "queued" });
    }
    if (request.url === "/api/v1/background-jobs/" + active.job?.id)
      return send(200, { ...active.job, status: "succeeded" });
    if (request.url === "/api/v1/downloads/" + active.job?.id)
      return send(200, {
        schema_version: 1,
        exported_at: new Date().toISOString(),
        account: {
          id: active.id,
          email: active.email,
          role: "member",
          created_at: new Date().toISOString(),
        },
        settings: { ...saved.settings, revision: saved.revision },
      });
    if (request.url !== "/api/v1/me") return send(404, {});
    if (request.method === "DELETE") {
      let body = "";
      for await (const chunk of request) body += chunk;
      const proof = JSON.parse(body);
      if (proof.confirm !== true || !proof.password) return send(422, {});
      if (request.headers["if-match"] !== `"${saved.revision}"`)
        return send(409, {});
      preferences.delete(active.email);
      profiles.delete(active.email);
      accounts.delete(active.email);
      active = undefined;
      setRefresh(response, "");
      return send(202, { status: "deleting" });
    }
    if (request.method === "PATCH") {
      let body = "";
      for await (const chunk of request) body += chunk;
      const { theme, locale, revision } = JSON.parse(body);
      if (revision !== saved.revision) return send(409, {});
      if (theme) saved.settings.theme = theme;
      if (locale) saved.settings.locale = locale;
      saved.revision++;
      preferences.set(active.email, saved);
    }
    return send(200, {
      email: active.email,
      id: active.id,
      ...saved,
    });
  }
  if (request.url === "/api/v1/auth/login") {
    let body = "";
    for await (const chunk of request) body += chunk;
    const { email, password } = JSON.parse(body);
    if (!accounts.has(email.toLowerCase()) || password === "incorrect-password")
      return send(401, {});
    active = {
      email: email.toLowerCase(),
      id: crypto.randomUUID(),
      csrf_token: "c".repeat(64),
    };
  } else if (
    [
      "/api/v1/auth/refresh",
      "/api/v1/auth/logout",
      "/api/v1/auth/csrf",
    ].includes(request.url)
  ) {
    if (
      !active ||
      request.headers.cookie !== "navigator_refresh=" + active.refresh
    )
      return send(401, {});
    if (request.url === "/api/v1/auth/csrf")
      return send(200, { csrf_token: active.csrf_token });
    if (request.headers["x-csrf-token"] !== active.csrf_token)
      return send(403, {});
    if (request.url === "/api/v1/auth/logout") {
      active = undefined;
      setRefresh(response, "");
      response.writeHead(204);
      return response.end();
    }
  }
  if (
    request.url === "/api/v1/auth/login" ||
    request.url === "/api/v1/auth/refresh"
  ) {
    active.refresh = crypto.randomUUID().replaceAll("-", "") + "x".repeat(11);
    active.access_token ??= crypto.randomUUID();
    setRefresh(response, active.refresh);
    return send(200, {
      access_token: active.access_token,
      csrf_token: active.csrf_token,
      expires_in: 600,
    });
  }
  if (request.method !== "POST" || request.url !== "/api/v1/auth/register")
    return send(404, {});
  try {
    let body = "";
    for await (const data of request) body += data;
    const email = JSON.parse(body).email.toLowerCase();
    if (!/^test-[a-f0-9-]+@example\.com$/.test(email)) return send(403, {});
    if (accounts.has(email)) return send(409, { error: { fields: [] } });
    accounts.add(email);
    send(201, { email, id: crypto.randomUUID() });
  } catch {
    send(400, {});
  }
});

api.listen(0, "127.0.0.1");
await once(api, "listening");
const env = {
  ...process.env,
  WEB_PORT: "14328",
  INTERNAL_API_URL: `http://127.0.0.1:${api.address().port}`,
  DISPOSABLE_REGISTRATION: "1",
};
const run = (...args) =>
  spawn(process.execPath, args, { env, stdio: "inherit" });
const web = run(
  "node_modules/next/dist/bin/next",
  "start",
  "-H",
  "127.0.0.1",
  "-p",
  env.WEB_PORT,
);
try {
  const url = `http://127.0.0.1:${env.WEB_PORT}/api/v1/health/ready`;
  for (let i = 0; i < 50 && web.exitCode === null; i++) {
    const ok = await fetch(url, { signal: AbortSignal.timeout(3000) })
      .then((r) => r.ok)
      .catch(() => false);
    if (ok && reachedFixture) break;
    await delay(200);
  }
  if (!reachedFixture || web.exitCode !== null)
    throw Error("No isolated fixture on port 14328");
  const [code] = await once(
    run("node_modules/@playwright/test/cli.js", "test"),
    "close",
  );
  if (code !== 0 || accounts.size !== 6 || active)
    throw Error("Fixture browser check failed");
  console.log(
    "Browser fixture passed with six surviving synthetic addresses and no live session.",
  );
} finally {
  web.kill();
  api.close();
  api.closeAllConnections();
}
