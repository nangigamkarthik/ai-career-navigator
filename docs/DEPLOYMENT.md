# Deployment plan

The foundation and registration run locally. Follow the [quick start](../README.md). The migration runner upgrades the existing local volume through `0002_users`. Rebuild both API and web when changing the contract. Use the configured loopback host and port for the entire registration request. No remote environment is provisioned.

## Local preflight

From the repository root, use `docker compose version` and `docker version`. The latter should show both client and server. If the Desktop Linux engine pipe is missing, inspect `docker context show`, start the intended local Linux container engine and wait for it to become ready. Confirm the context points to a local engine before any state-changing operation. A CLI version alone does not prove connectivity.

Windows development can use PowerShell with Linux containers. Quote the repository path because it contains spaces and an ampersand. Set a simple Compose project name such as `career-navigator`. Keep credentials and uploaded files outside synced folders. Use named volumes for database and object storage. Git ignores alone do not prevent cloud sync.

## Local topology and planned extensions

```mermaid
flowchart LR
    User[Local browser] -->|Loopback| Web[Web and same-origin proxy]
    Web --> API[Private API]
    DB[(PostgreSQL)] -->|Healthy| M[Migration runner]
    M -->|Exit success| API
    API --> DB
    API --> Files[(Private files)]
    W[Worker from Phase 2] --> DB
    W --> Files
    W --> S[Isolated conversion]
    W --> L[Optional local inference]
```

1. [configure.py](../scripts/configure.py) creates three random passwords on first use and prints the path to `local.env` under the user's local app data or `~/.config/career-navigator`. Preserve this file. Do not print expanded Compose configuration or share database credentials. Local environment variables override values in the file. See [.env.example](../.env.example).
2. `WEB_PORT` defaults to 3210 on loopback. The browser uses relative paths. Only the Next.js server knows the internal API URL. The database has no published port. API settings allow `LOG_LEVEL` of info, warning or error and `PROBE_TIMEOUT` of 0.1 to 1.8 seconds, default 1.5. The remaining time leaves room for response processing.
3. PostgreSQL 18 uses a named volume mounted at `/var/lib/postgresql`. Role initialization runs only for a fresh data directory. Never replace credentials independently of the stored roles. Alembic uses its own login. The API receives only the runtime password. Local Docker administrators remain trusted. Use managed secrets before any shared deployment.
4. Compose waits for database health, migration success and API liveness. See [Compose dependency conditions](https://docs.docker.com/compose/how-tos/startup-order/). Check `docker compose --env-file $cfg ps -a`. An exited migration with code 0 is expected. Allow the web process to finish starting. A 503 from readiness means check the database or migration revision. A 502 means check the internal API connection.
5. To resume after `stop`, reuse the same settings and `docker compose --env-file $cfg up -d --wait`. Rebuild after changes. Do not delete volumes to diagnose startup errors. If a migration fails, inspect the sanitized error and repair the migration before continuing.

The frontend Docker build uses the public Yarn registry mirror with npm integrity hashes because the npm endpoint returned a certificate timing error on the initial host. Set `--build-arg NPM_REGISTRY=https://registry.npmjs.org` on `docker compose --env-file $cfg build web` to use the npm registry when available. Keep TLS verification enabled.

Workers, private files, inference and conversion in the diagram belong to future phases.

## Release and recovery

Build immutable images once per reviewed release. Check migrations on a restored copy, use additive schema changes before retiring columns, back up database and matching objects together, and verify readiness and a synthetic journey after rollout. Roll back to the previous compatible image on failure. For incompatible data changes stop writes and use a tested forward fix or approved recovery plan. Never assume a downgrade is lossless.

For a future approved AWS-compatible deployment, use TLS ingress, private Linux services, managed or self-hosted PostgreSQL, S3-compatible private objects and runtime secrets. Require a cost review, privacy review and explicit deployment approval. A local release is sufficient for the portfolio. Alert on sustained readiness failures, job age, deletion backlog and elevated error rate. Record restore time and data loss from rehearsal before claiming recovery objectives.
