# Deployment plan

Phase 6.5 requires Alembic head `0018_practice`. The Compose migration service adds an empty session table and access policies. No additional service, model or credentials are required. A downgrade drops all practice answers.

Phase 6.4 requires Alembic head `0017_rounds`. The existing Compose migration service adds the private table. Existing applications start with no rounds. Downgrading removes all scheduled rounds and preparation notes.

Phase 6.3 requires Alembic head `0016_resume_link` on the project's PostgreSQL 18 stack. Existing applications start unlinked. Downgrading removes associations but retains the approved snapshots.

Phase 6.2 requires Alembic head `0015_details`. Existing rows keep null values until edited. Rebuild both services. Downgrading drops the four optional fields.

Phase 6.1 requires Alembic head `0014_tracker`. Rebuild the web and API services together using Compose. The migration adds the two tracking tables. Downgrading removes tracking history.

Phase 5.4 requires Alembic head `0013_roadmaps`. The existing Compose migration service creates both tables before API readiness. Rebuild the API and web services together. No additional credentials or model are required. Downgrading drops saved progress.

## Phase 5.2 · Optional MiniLM setup

Run `python apps/backend/app/retrieval/model.py` from the checkout with internet access. This explicit installer downloads the public tokenizer and quantized ONNX export from the pinned Hugging Face revision. It checks both digests in the [adapter](../apps/backend/app/retrieval/model.py). Use the x86-64 CPU build with AVX2. Allow about 24 MB for the two files plus runtime and working memory. Keep the ignored `.tools/minilm` folder out of Git. Compose mounts only that folder into the API read-only. Restart the API when replacing previously loaded assets.

Without these files, a normal Compose startup still supports keywords. A request for another mode reports fallback. No Hugging Face token or inference API is required. The model is loaded lazily. Use [the test commands](TESTING.md) to verify the actual runtime.

Phase 4.2 requires migration 0012 and matching API, worker, parser and web builds. Use the existing Compose upgrade command. No new service, API key or exposed port is required. The parser container now also handles Classic rendering. Worker downtime delays expired job cleanup and generation. Reopen the approved version and request a new PDF after recovery.

Follow the [quick start](../README.md) including `python scripts/configure.py` on upgrades. It appends missing signing keys and the worker password to the private file without replacing database credentials. The migration runner targets `0011_tailoring`. Rebuild API, worker, parser and web. Use the same loopback host and port for the whole journey. Compose explicitly allows HTTP only for local development. No remote environment is provisioned.

Phase 4.1 needs no model installation. Leave `NAVIGATOR_LOCAL_MODEL` empty for offline rules. For optional ranking, use a trusted, offline Ollama host with an already installed license-reviewed model. Set that model's local name in the private environment file and recreate the worker. The fixed Docker Desktop endpoint is `host.docker.internal:11434/api/generate`. The app cannot verify whether a host service forwards data. Do not enable this setting for a remote-backed service. No public listener is needed for the default path. The user also opts in on each new request. Unavailable ranking falls back to rules.

Each disposable integration run uses a random `navigator-check-*` project. Teardown removes its containers, network and test volumes. The built API and web images may remain. Images share layers, so adding the sizes of their tags can overstate actual usage. Inspect `docker system df` and `docker image ls --filter "reference=navigator-check-*"`. The persistent application's PostgreSQL volume is separate.

The parser has no network, host mounts or application secrets. A named volume carries the Unix socket only. The worker waits for parser startup. The API can accept work while processing is offline. A healthy readiness probe checks the database and schema only. Verify parsing with the [synthetic journey](learning/03-documents.md). If jobs stall, check worker and parser status, restore both services and check the library before resubmitting.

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
    W[Worker from Phase 2] --> DB
    W -->|Unix socket| S[Isolated resume parser]
    W --> L[Optional local inference]
```

1. [configure.py](../scripts/configure.py) creates four random passwords and two keys on first use and prints the path to `local.env` under the user's local app data or `~/.config/career-navigator`. Preserve this file. Do not print expanded Compose configuration or share database credentials. Local environment variables override values in the file. See [.env.example](../.env.example).
2. `WEB_PORT` defaults to 3210 on loopback. The browser uses relative paths. Only the Next.js server knows the internal API URL. The database has no published port. API settings allow `LOG_LEVEL` of info, warning or error and `PROBE_TIMEOUT` of 0.1 to 1.8 seconds, default 1.5. The remaining time leaves room for response processing.
3. PostgreSQL 18 uses a named volume mounted at `/var/lib/postgresql`. Role initialization runs only for a fresh data directory. Never replace credentials independently of the stored roles. Alembic uses its own login. The API receives only the runtime password. Local Docker administrators remain trusted. Use managed secrets before any shared deployment.
4. Compose waits for database health, migration success and API liveness. See [Compose dependency conditions](https://docs.docker.com/compose/how-tos/startup-order/). Check `docker compose --env-file $cfg ps -a`. An exited migration with code 0 is expected. Allow the web process to finish starting. A 503 from readiness means check the database or migration revision. A 502 means check the internal API connection.
5. To resume after `stop`, reuse the same settings and `docker compose --env-file $cfg up -d --wait`. Rebuild after changes. Do not delete volumes to diagnose startup errors. If a migration fails, inspect the sanitized error and repair the migration before continuing.

The frontend Docker build uses the public Yarn registry mirror with npm integrity hashes because the npm endpoint returned a certificate timing error on the initial host. Set `--build-arg NPM_REGISTRY=https://registry.npmjs.org` on `docker compose --env-file $cfg build web` to use the npm registry when available. Keep TLS verification enabled.

The one-shot `worker-role` service uses the database administrator login to run [worker.sql](../infrastructure/docker/db/worker.sql) on both new and existing volumes before Alembic. It creates the login only if absent. Both `worker-role` and `migrate` should exit with code 0. The ongoing account worker receives only its own password. The API readiness endpoint covers the database and schema. Test worker processing via the isolated export and erasure journeys. A running worker logs an overdue cleanup warning after 24 hours. A stopped worker cannot report its own outage. Separate file storage, inference and conversion remain planned.

## Release and recovery

Build immutable images once per reviewed release. Check migrations on a restored copy, use additive schema changes before retiring columns, back up database and matching objects together, and verify readiness and a synthetic journey after rollout. Roll back to the previous compatible image on failure. For incompatible data changes stop writes and use a tested forward fix or approved recovery plan. Never assume a downgrade is lossless.

For a future approved AWS-compatible deployment, use TLS ingress, private Linux services, managed or self-hosted PostgreSQL, S3-compatible private objects and runtime secrets. Require a cost review, privacy review and explicit deployment approval. A local release is sufficient for the portfolio. Alert on sustained readiness failures, job age, deletion backlog and elevated error rate. Record restore time and data loss from rehearsal before claiming recovery objectives.
