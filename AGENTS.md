# Working agreement

Read this file, [status](docs/PROJECT_STATUS.md), [backlog](docs/TASKS.md), and the linked design for your task before editing. The initial brief authorizes Phase 0 only in the planning session. Subsequent work proceeds in small increments by phase. Do not label planned functionality as shipped.

## Workflow

Phase 1 verification commands live in [testing](docs/TESTING.md). On this Windows host use the Docker test target when application control blocks the local virtual environment. Files in this checkout may sync to OneDrive. Keep credentials outside the checkout with `scripts/configure.py`. Use the isolated integration test for database failure experiments.

1. Inspect `git status --short --branch`, staged and unstaged diffs, relevant files and dependencies. Preserve user work. Pick one ready ticket, state the approach, check its dependencies and claim its allowed paths in the shared task record via the integrator.
2. Follow [the architecture](docs/ARCHITECTURE.md). Keep policy and scoring in services or pure domain functions, I/O in adapters and HTTP handlers thin. Use a migration for every schema change. No speculative services or empty directories.
3. Agree on [API contracts](docs/API_DESIGN.md) before parallel client/server edits. Once implemented, generate clients from FastAPI OpenAPI. A single integrator owns contract updates, lockfile reconciliation, migration order, shared docs and merge review. Parallel contributors use separate `codex/<ticket>-<topic>` branches or worktrees once a base commit exists. Never edit overlapping files at the same time.
4. Implement the smallest demonstrable increment with tests. Check official library docs before introducing an API. Pin compatible stable dependencies and review licenses. Run applicable checks in [testing](docs/TESTING.md), inspect diffs for data leaks and performance, correct failures and rerun. Report exact commands, outcomes and unrun checks.
5. Update design, tests, status, tasks and changelog after meaningful changes. Record significant decisions under `docs/decisions/`. Finish with phase, completed task, summary, changed files, decisions, commands, results, blockers, verification, learning point, suggested commit and next ticket. Do not commit or publish by default.

## Teach while building

The owner is a computer science student using this repository as a learning space. At each milestone explain the problem, technology, method, alternatives and trade-offs in plain language. Trace one example through actual files as they appear. Include a small prediction or debugging exercise, expected reasoning, interview question and answer, and a brief recall check. Do not gate implementation on quiz answers.

Update [the learning path](docs/learning/README.md), the relevant phase notes and [interview prep](docs/learning/INTERVIEW_PREP.md) with each meaningful increment. Distinguish designs from implemented behavior and measured evidence. Include links to code, tests and official references as they become available. Never infer the student's mastery or claim experience they have not demonstrated.

## Boundaries

- Follow [security](docs/SECURITY.md) and [AI design](docs/AI_ARCHITECTURE.md). Use synthetic or explicitly authorized data. Scope every private query, file, vector, cache entry and job by authenticated owner. Never log credentials, prompts, documents or personal content.
- Require source evidence and human review for claims. Preserve ongoing and proposed status. Label estimates. No scraping around access controls, automatic applications or messages. No external processing of private data without explicit informed consent.
- Keep a free local path. Ask before major architectural changes, unresolved material requirement conflicts, paid services, destructive actions, publication, external deployment or sending sensitive data to a new provider. Never discard uncommitted work.
- Definition of done requires integration, validation, authorization where applicable, useful failure states, passing executed tests, documentation, a repeatable demonstration and no known critical security defect. Mark gaps explicitly.
