// Run from apps/frontend after a production build. Only synthetic addresses enter memory.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as delay } from "node:timers/promises";
import probes from "../../../packages/api-contracts/probes.json" with { type: "json" };

const accounts = new Set();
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
  if (code !== 0 || accounts.size !== 2)
    throw Error("Fixture browser check failed");
  console.log("Browser fixture passed with two distinct synthetic addresses.");
} finally {
  web.kill();
  api.close();
  api.closeAllConnections();
}
