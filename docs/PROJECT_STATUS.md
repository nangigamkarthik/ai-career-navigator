# Project status

**2026-12-21 · Phase 1 complete · Project foundation**

| Area | State |
| --- | --- |
| Initial repository | Empty Git repository on master, no commits, tracked files, configured remotes or pre-existing user changes observed |
| Completed | Product scope and pilot proposal, technology decisions, system and sequence diagrams, logical schema, v1 contract, AI and security plans, delivery roadmap, task ownership and learning material |
| Implemented features | Database roles and baseline migration, live and ready probes, generated contract, Next.js status page and local test workflow |
| In progress | No active implementation. Foundation running locally at [System status](http://127.0.0.1:3210) |
| Pending | Phases 2–9, user pilot and all career product features |
| Important decisions | Local modular monolith, PostgreSQL, evidence-backed immutable versions, deterministic estimates, optional local inference, no external processing by default |
| Known issues | Windows application control blocked the Python virtual environment launcher. Use the Linux test target. npm's primary registry reported a certificate timing error. TLS verification remained enabled using the public Yarn mirror |
| Technical debt | React lint plugin limits ESLint compatibility to the deprecated 9.x series. Revisit on upgrade. Evaluate resource limits under load. Install no model until license and resource needs are checked |
| Blockers | Docker Desktop Linux engine started successfully. Hosted CI has not run. No remote is configured |
| Next task | [I20a](TASKS.md) · Define identity fixtures and test registration with the first product migration |

## Environment observed

Windows x64, PowerShell 7.7.0, Git 2.53.0.windows.1, Node 24.13.1, npm 11.8.0, Python 3.11.9 via `python`, Docker CLI 29.3.1 and Compose v5.1.1. The `py` launcher found no installations. The global npm package listing reported a missing global directory. Neither is required by the container-first plan. No host `uv`, `psql`, `redis-server`, `ollama` or `make` found on PATH. Plan Python 3.13 in the backend image. No global tooling changes required.

## Phase 1 verification

The production images built from a clean copy of files selected by Git, with no host dependencies or private environment file in the source. The repeat build used Docker's cached dependency layer. Compose started successfully, migration exited 0, and the API, web and database containers reported healthy. Both loopback probes returned 200 with the expected JSON. The root repository had no commit to clone. No commit or publication was made.

The backend container passed 11 pytest cases including OpenAPI drift. The frontend passed 5 Vitest tests, type checking, lint, formatting, client regeneration comparison and the host production build. Ruff passed. PostgreSQL integration passed including repeated migration, denied runtime privileges, stale schema, real outage and recovery. All 4 Playwright cases passed on Compose with headless Edge after a temporary preview showed two initial-load failures. [Instructions and measured observations](TESTING.md) · [Request walkthrough](learning/01-request-walkthrough.md).

GitHub Actions was configured and its YAML parsed locally. No remote workflow, physical mobile device, real applicant data, load testing or AI processing was involved. The CLI's deprecation warning affects the pinned development linter. A diagnostic install with a shorter network deadline timed out on a mirror package. The Dockerfile retains npm's regular retry behavior.

## Phase 0 historical verification log

- Git inspection confirmed an empty initial worktree and no existing agent instructions.
- Docker CLI and Compose version commands succeeded. Server query for the `desktop-linux` context failed because the named pipe was absent. The exact cause has not been established.
- Documentation checks passed for 20 Markdown files, 64 internal links, 29 tables, 5 JSON examples, 9 Mermaid diagrams, 13 requirement IDs and both worked score calculations. Used Node with Markdown-it, Mermaid and jsdom outside the repository. Syntax checks do not verify visual rendering or reachability of external links.
- Dependency review moved the basic durable worker to Phase 2 for account exports and erasure. Phase 3 extends it for isolated document processing.
- No application builds, migrations, runtime security checks, automated application tests, AI evaluations, hosted workflows or deployments were performed. No real applicant data was used.
