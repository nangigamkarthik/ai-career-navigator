# Testing and evidence

## Phase 6.5 · Mock interviews

Follow the [manual lab](learning/06-practice.md). The [unit suite](../apps/backend/tests/test_practice.py) exercises all 15 combinations of category and difficulty, title fallback, visible cues and invalid answers. The [database scenario](../tests/integration/session_scenario.py) races two different answers, replays the winner, checks cross-owner denial and deletes by revision. The [proxy test](../apps/frontend/tests/paths.test.ts) checks nested routes. [Playwright](../apps/frontend/tests/browser/profile.e2e.mjs) submits one answer, reloads, resumes, finishes, reviews and deletes the attempt.

Run from the repository root in PowerShell with the existing pinned dependencies and prepared model. Stop on a failing command. Use the Linux test target for Python on this Windows host.

```powershell
Push-Location apps/backend
python export_contract.py
Pop-Location
npm.cmd --prefix apps/frontend run contract
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm -v "$PWD/.tools/minilm:/models/minilm:ro" navigator-tests python -m pytest -q --tb=short
Push-Location apps/frontend
foreach ($check in @("check-format","lint","typecheck","test","build")) {
    npm.cmd run $check
    if ($LASTEXITCODE) { throw $check }
}
Pop-Location
$env:BROWSER_CHANNEL="chrome"
python tests/integration/compose_smoke.py --browser
```

The first local backend run passed all 21 practice cases and hit the six-second fallback in the existing semantic paraphrase test. The search timeout and assertions were left unchanged. The full rerun passed all 295 tests with the pinned local model. Ruff passed on 106 Python files. All 39 frontend tests, formatting, lint, type checks and the production build passed. The isolated PostgreSQL scenario passed the practice concurrency, replay, owner isolation, feedback, completion and deletion assertions.

## Phase 6.4 · Interview scheduling

Local results include 274 passing backend tests, 38 passing frontend tests and 102 Python files checked by Ruff.

Use the contract commands in Phase 5.5 and the Docker, Ruff, frontend and Chrome commands in Phase 5.4 below. [Validation](../apps/backend/tests/test_rounds.py) covers offsets, invalid dates, modes and field limits. [Reminder tests](../apps/frontend/tests/interview-time.test.ts) check boundaries. The [database scenario](../tests/integration/session_scenario.py) exercises competing inserts, cross-application edits, rollback and deletion. The [browser test](../apps/frontend/tests/browser/profile.e2e.mjs) adds two rounds, reloads, edits, completes and removes. [Manual demo](learning/06-interviews.md).

## Phase 6.3 · Resume links

The local backend suite passed 258 tests, the frontend suite passed 37 and Ruff checked 99 Python files. The frontend production build passed.

Use the contract commands in Phase 5.5 and the Docker, Ruff, frontend and Chrome commands in Phase 5.4 below. The [unit tests](../apps/backend/tests/test_resume_link.py) check explicit unlinking and malformed inputs. The [database scenario](../tests/integration/session_scenario.py) checks duplicate titles, owner boundaries, revision conflicts and cascading source deletion. The [browser scenario](../apps/frontend/tests/browser/profile.e2e.mjs) previews an earlier version, links it, reloads, switches versions and cancels then confirms unlinking. [Manual steps](learning/06-resume-links.md).

## Phase 6.2 · Application details

Use the Phase 5.5 contract commands and Phase 5.4 Docker, Ruff, frontend and Chrome commands below. Local unit checks passed for 250 Python tests and 36 frontend tests. Ruff checked 97 files. [Validation cases](../apps/backend/tests/test_details.py) cover leap days, limits and timestamps. [Integration tests](../tests/integration/session_scenario.py) exercise offsets, access, stale revisions and clearing. [Browser checks](../apps/frontend/tests/browser/profile.e2e.mjs) save a past reminder, reload, verify local time and clear it. [Manual demo](learning/06-details.md).

## Phase 6.1 · Application tracker

Local checks passed for 239 Python tests, 36 frontend tests and Ruff across 95 files. [Unit tests](../apps/backend/tests/test_tracker.py) exercise every status pair. The [API scenario](../tests/integration/session_scenario.py) checks draft rejection, private access, duplicate creation, racing writes, history and conditional deletion. [Browser checks](../apps/frontend/tests/browser/profile.e2e.mjs) cover board and table parity, reload, interview progression, cancel and removal. See [manual demo](learning/06-tracker.md).

Use the contract commands in Phase 5.5 and the Docker, Ruff, npm and Chrome commands in Phase 5.4 below. The disposable database upgrades to `0014_tracker`. These are synthetic tests using desktop and mobile viewport sizes.

## Phase 5.5 · Career assistant

Local checks passed for 202 Python tests, 35 frontend tests and Ruff across 92 Python files. [Synthetic cases](../apps/backend/tests/test_assistant.py) include alias handling, near misses, hostile text, duplicate citations and source offsets. These checks test fixed rules. There is no free-form model benchmark.

The [API scenario](../tests/integration/session_scenario.py) checks a second owner, malformed questions, an edited project and a removed resume. The [browser test](../apps/frontend/tests/browser/profile.e2e.mjs) asks about PostgreSQL, opens the citation, changes to a hiring prediction and verifies refusal. [Try the manual demo](learning/05-assistant.md).

Regenerate contracts from the root, then use the same Docker, Ruff, frontend and isolated Playwright commands in Phase 5.4 below. Run `npm.cmd run format` in apps/frontend before the frontend checks if editing the client.

```powershell
$env:PYTHONPATH="$PWD/.tools/compat311"
Push-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
Pop-Location
```

## Phase 5.4 · Saved learning plans

The [Python tests](../apps/backend/tests/test_roadmaps.py) cover all nine paths, including zero gaps, and reject forged fields and ambiguous checkbox values. Local results include 182 passing backend tests, 34 passing frontend tests, 90 Python files checked by Ruff and a successful frontend production build.

[API checks](../tests/integration/session_scenario.py) race two saves and two updates, test owner isolation and reverse a completion. The [browser test](../apps/frontend/tests/browser/profile.e2e.mjs) checks estimated time, reload, undo and the guide link on desktop and mobile viewports. The disposable database checks persisted completions and access without a session. Use [the synthetic walkthrough](learning/05-roadmaps.md) for a manual demo. Viewport emulation does not establish physical device compatibility.

Run from the repository root with Docker Desktop and Chrome available. The MiniLM mount uses the optional Phase 5.2 setup.

```powershell
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .; if ($LASTEXITCODE){exit 1}; docker run --rm -v "$PWD/.tools/minilm:/models/minilm:ro" navigator-tests python -m pytest -q --tb=short
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
Push-Location apps/frontend
foreach ($check in @("check-format","typecheck","lint","test","build")) {npm.cmd run $check; if ($LASTEXITCODE){throw $check}}
Pop-Location
$env:BROWSER_CHANNEL="chrome"; python tests/integration/compose_smoke.py --browser
git -c core.safecrlf=false diff --check
git diff --cached --check
```

## Phase 5.3 · Career comparison

The pinned Python container passed 167 tests including [all 36 path pairs](../apps/backend/tests/test_career.py), null estimates without skill evidence, changed confirmation and invalid selections. Ruff checked 87 files. Frontend formatting, type checking, lint and a production build passed. After the build, two more [private proxy cases](../apps/frontend/tests/paths.test.ts) brought the suite to 33 passing tests. The isolated [API scenario](../tests/integration/session_scenario.py) verified inaccessible reviews, input validation, actual fact references, coverage and removal.

The [browser scenario](../apps/frontend/tests/browser/profile.e2e.mjs) compares Backend development and Data analytics and switches to Data engineering. It checks viewport overflow and captures paths.png. See the [manual demonstration](learning/05-career-paths.md). This is a synthetic functional test. It cannot establish that the example checklists represent hiring criteria. No physical phone or labor market study was used.

```powershell
$env:PYTHONPATH="$PWD/.tools/compat311"
Push-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
Pop-Location
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm -v "$PWD/.tools/minilm:/models/minilm:ro" navigator-tests python -m pytest -q --tb=short
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
Push-Location apps/frontend
foreach ($check in @("format","check-format","typecheck","lint","test","build")) {npm.cmd run $check}
Pop-Location
$env:BROWSER_CHANNEL="chrome"
python tests/integration/compose_smoke.py --browser
git -c core.safecrlf=false diff --check
git diff --cached --check
```

## Phase 5.2 · Local MiniLM evaluation

The isolated Compose suite passed 14 Chrome cases across desktop and mobile viewports with MiniLM mounted. The API returned the requested semantic and hybrid modes for synthetic profile search. A second account had no hits. Both browsers checked the hybrid status and a cited profile result. Log checks and disposable volume cleanup passed. A separate run of `docker run --rm navigator-tests` without assets passed 160 tests and skipped the real-model comparison. An explicit missing-model check returned keyword results.

The first hosted check exposed a formatting discrepancy. The image started inside the backend, so Ruff applied different defaults to three repository-level scripts. Commit e327bd0 sets the working directory and shares the backend configuration. The reformatted scripts retained identical Python syntax trees. Both Docker Ruff commands in [the workflow](../.github/workflows/foundation.yml) passed on 85 files. The browser run preceded a singular/plural result-count wording correction.

The real-model suite passed 161 tests in both the pinned Linux Python 3.13 image and the local Python 3.11 compatibility environment. [Results](learning/05-semantic.md) matched across both platforms. The [comparison](../apps/backend/tests/test_semantic.py) uses the existing synthetic cases. It checks excerpts, the missed paraphrase, vector validation, fallback, normalization and rank fusion. Linux scored all 13 queries per mode in 0.003 seconds for keywords, 1.101 seconds for semantic and 0.949 seconds for hybrid in a single run after model initialization. These timings exclude database and HTTP work. They do not establish a latency advantage between the model modes.

Frontend formatting, lint, type checking, 31 tests and the production build passed. Reproduce in PowerShell from the repository root. The installer is optional for keyword-only runs. The real-model test skips without the model. No hosted evaluation or large-corpus load test was run.

```powershell
python apps/backend/app/retrieval/model.py
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm -v "$PWD/.tools/minilm:/models/minilm:ro" navigator-tests python -m pytest -q -s --tb=short
docker run --rm navigator-tests python -m pytest -q -rs tests/test_semantic.py
Push-Location apps/frontend
foreach ($check in @("format","check-format","typecheck","lint","test","build")) {npm.cmd run $check}
Pop-Location
$env:BROWSER_CHANNEL="chrome"
python tests/integration/compose_smoke.py --browser
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
git diff --cached --check
```

For the optional local compatibility check I ran `.tools/bin/uv.exe lock --project apps/backend --cache-dir .tools/checkcache` and `python -m pip install --target .tools/minilm-deps --disable-pip-version-check numpy==2.3.5 onnxruntime==1.23.2 tokenizers==0.22.2`. From apps/backend with the compatibility and model dependency directories on PYTHONPATH and NAVIGATOR_MINILM pointing to the verified files, I ran `python export_contract.py`, `npm.cmd --prefix ../frontend run contract` and `python -m pytest -q --tb=short -p no:cacheprovider`. Pip warned of conflicts with unrelated host packages outside the isolated target. Windows emitted a pyreadline3 console disposal warning after the passing run. Use the pinned container for reproducibility.

## Phase 5.1 · Private retrieval

All 14 Chrome cases passed on the full rerun. The initial mobile journey timed out waiting for resume parsing before search. The rerun used the same timeout without concurrent builds. [Desktop](screenshots/search-desktop.png) and [mobile viewport](screenshots/search-mobile.png) both showed three source types. The browser verified the resume filter, a section reference, and an empty query result. Log sentinel and disposable database cleanup checks passed. Ruff checked 82 files.

152 tests passed locally and in the locked Python image. The [benchmark](../apps/backend/tests/test_retrieval.py) measured mean Recall@5 0.8571 and MRR@5 0.9000 across ten answerable queries, 3/3 abstentions and 15/15 exact source slices. The [walkthrough](learning/05-search.md) explains misses and limitations. The [API scenario](../tests/integration/session_scenario.py) checks invalid input, missing sessions, a second owner, proposed and unconfirmed evidence, scoped queries, alias resolution, original posting offsets, edits and cascading deletion.

Reproduce from the repository root with the existing test dependencies. The frontend checks through test ran again after adding a proxy test. All 31 passed. The production build passed. No model, real personal data, physical device or load benchmark was used.

```powershell
$env:PYTHONPATH="$PWD/.tools/compat311"
Push-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
python -m pytest -q --tb=short -p no:cacheprovider -s tests/test_retrieval.py
python -m pytest -q --tb=short -p no:cacheprovider
Pop-Location
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
Push-Location apps/frontend
foreach ($check in @("format","check-format","typecheck","lint","test","build")) {npm.cmd run $check}
Pop-Location
$env:BROWSER_CHANNEL="chrome"
python tests/integration/compose_smoke.py --browser
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
git -c core.safecrlf=false diff --check
git diff --cached --check
```

Local Compose used the Phase 4.2 upgrade commands below. Readiness reported healthy database and schema. Login returned HTTP 200.

## Phase 4.2 · Approval and PDF

The disposable Compose run passed all 14 Chrome cases after restarting Docker Desktop and retrying a failed web startup. See the [desktop](screenshots/versions-desktop.png) and [mobile](screenshots/versions-mobile.png) previews. Both PDF downloads were rendered with pdftoppm and inspected visually. pypdf extracted exactly the synthetic name, Skills heading and approved PostgreSQL sentence in order from each. The journey saved two versions, selected the first and removed the linked document. Database checks found zero remaining versions and PDF jobs. Log checks and isolated volume cleanup passed.

Frontend formatting, type checking, lint, 30 unit tests and the production build passed. The last two proxy tests were added after the production build and the frontend checks were rerun without rebuilding. The local upgrade used `$cfg=python scripts/configure.py`, `docker compose --env-file $cfg config --quiet` and `docker compose --env-file $cfg up -d --build --wait --wait-timeout 120`. The readiness probe reported database and schema OK and login returned HTTP 200.

From the repository root in PowerShell with existing dependencies, use the following checks.

```powershell
.tools/bin/uv.exe lock --project apps/backend --cache-dir .tools/checkcache
python -m pip install --target .tools/compat311 --disable-pip-version-check reportlab==4.4.10
$env:PYTHONPATH="$PWD/.tools/compat311"
Push-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
python -m pytest -q --tb=short -p no:cacheprovider
Pop-Location
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
Push-Location apps/frontend
foreach ($check in @("format","check-format","typecheck","lint","test","build")) {npm.cmd run $check}
Pop-Location
$env:BROWSER_CHANNEL="chrome"
python tests/integration/compose_smoke.py --browser
git -c core.safecrlf=false diff --check
git diff --cached --check
```

144 backend tests passed in the local compatibility environment and in the pinned Python 3.13 image. Ruff checked 78 files. [Unit tests](../apps/backend/tests/test_versions.py) check original wording, forged changes, unsupported glyphs, long words and inert markup. Poppler rendered a synthetic three-section sample for visual inspection. The isolated [API test](../tests/integration/session_scenario.py) verified one 201 and one 409 from competing approvals, denied cross-account access, confirmed the extracted project text, and checked retained content after edits and removal after source deletion.

Use [the demonstration](learning/04-approval.md) with synthetic data. The optional model was disabled. No live inference, real phone, load testing, hosted CI, or 15-minute PDF expiry soak was run.

## Phase 4.1 · Evidence-backed suggestions

The combined rerun passed all 14 Chrome cases and the database cleanup and log checks. The [review journey](../apps/frontend/tests/browser/profile.e2e.mjs) rejected a proposal, reversed the decision, reloaded the comparison and verified persistence. See [desktop](screenshots/tailoring-desktop.png) and [mobile viewport](screenshots/tailoring-mobile.png). Removing the linked upload deleted the dependent comparison and draft.

2026-12-26 — 140 tests passed in both the Python 3.13 image and the optional 3.11 environment. The full compatibility run used the targeted pytest command below without the filename. Ruff checked 73 files. Prettier, TypeScript, lint, all 28 frontend tests and the production build passed. Compose applied migration 0011. Readiness returned database and schema OK and login returned HTTP 200.

The [gateway and proposal tests](../apps/backend/tests/test_tailoring.py) cover a valid permutation, priority inversion, invented prose, repeated or missing indices, wrong types, disabled models, simulated HTTP failure, omitted evidence and status preservation. A simulated HTTP connection exercises the client payload. A live Ollama model was not installed or benchmarked. The [proxy tests](../apps/frontend/tests/tailoring.test.ts) cover keyed submission, route restrictions and the job result path.

The [isolated API scenario](../tests/integration/session_scenario.py) requests local mode with the model explicitly disabled. It verifies fallback, foreign reads and writes, replay and conflicting keys, rejection of edited payloads, stale decisions, reversible decisions, changed evidence and removal. The first desktop run exposed a false stale response when a skill was reconfirmed without changing its content. Compare the collection, values and current confirmation against the pinned facts. The draft revision still protects simultaneous decisions.

From the repository root, use the commands below with installed dependencies. The optional compatibility directory is used for contract export and targeted checks. The Linux test target verifies the locked environment.

```powershell
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
$env:PYTHONPATH="$PWD/.tools/compat311"
Push-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
python -m pytest -q --tb=short -p no:cacheprovider tests/test_tailoring.py
Pop-Location
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
Push-Location apps/frontend
foreach ($check in @("check-format","typecheck","lint","test","build")) { npm.cmd run $check }
Pop-Location
$env:BROWSER_CHANNEL="chrome"
python tests/integration/compose_smoke.py --browser
git -c core.safecrlf=false diff --check
git diff --cached --check
git apply --reverse --check --cached .tools/phase-2.1.patch
```

The local app uses the startup commands documented in Phase 3.1. See [the synthetic lab](learning/04-tailoring.md). No hosted CI, physical mobile hardware, real user files or external model calls were used.

## Phase 3.2 · Job review and comparison

The combined run of `$env:BROWSER_CHANNEL="chrome"` and `python tests/integration/compose_smoke.py --browser` passed 14 cases, seven per viewport. The final comparison cascade, session counts, log checks and isolated volume cleanup passed.

2026-12-26 — The locked Python image passed 128 tests. The compatibility interpreter passed the 12 [matching tests](../apps/backend/tests/test_matching.py). Ruff checked 64 files. Formatting, type checks, lint, 26 Vitest tests and the production build passed. [Proxy tests](../apps/frontend/tests/jobs.test.ts) cover Unicode positions, excluded routes and Location reconstruction. The persistent Compose app upgraded to 0010, reported database and schema ready and returned 200 on login.

The [two-owner scenario](../tests/integration/session_scenario.py) tests altered source offsets, forged scores, foreign jobs, stale revisions, unconfirmed postings, repeated comparisons and snapshot deletion. The [browser journey](../apps/frontend/tests/browser/profile.e2e.mjs) applies a preferred priority to Docker, selects a corrected PDF, verifies 38.46% with Postgres as a PostgreSQL alias and reopens the explanation. See [desktop](screenshots/matching-desktop.png) and [mobile viewport](screenshots/matching-mobile.png). Synthetic data only. No hosted CI, physical mobile hardware, employer validation or separate fixture browser rerun for this increment.

Run the [repeatable commands](#repeatable-checks-for-phases-23-through-26) with the current 0010 harness. For the optional targeted test, set `$env:PYTHONPATH="$PWD/.tools/compat311"` at the root, then run `python -m pytest -q --tb=short -p no:cacheprovider tests/test_matching.py` from apps/backend. Regenerate OpenAPI there with `python export_contract.py` and follow with `npm.cmd --prefix ../frontend run contract`. Use the Phase 3.1 startup commands above the earlier browser results. The [lab](learning/03-matching.md) explains the two worked scores.

## Phase 3.1 · Private resume intake

The local stack upgraded to 0009 with the worker running, the parser healthy, the database and schema ready, and HTTP 200 on `/login`. The separate in-memory browser fixture passed its 14 earlier regression cases. It omits resume processing, which runs against the real backend in the combined suite. Next.js warns about `next start` with standalone output in this fixture. Compose runs the production standalone server directly.

```powershell
$cfg=python scripts/configure.py
docker compose --env-file $cfg config --quiet
docker compose --env-file $cfg up -d --build --wait --wait-timeout 120
docker compose --env-file $cfg ps -a
curl.exe -fsS http://127.0.0.1:3210/api/v1/health/ready
curl.exe -fsS -o NUL -w "%{http_code}" http://127.0.0.1:3210/login
```

2026-12-25 — Both the locked Python 3.13 image and optional Python 3.11 environment passed 116 tests including schema drift. Ruff checked 55 files. Formatting, TypeScript, lint, 24 Vitest cases and the production Next.js build passed. The new [proxy tests](../apps/frontend/tests/documents.test.ts) include exactly 5 MiB and one byte over. [Parser and transport cases](../apps/backend/tests/test_documents.py) cover Unicode spans, duplicate and empty headings, textless PDFs, encrypted and active PDF fixtures, unsafe ZIP members, excessive expansion, invalid XML, request guards and safe errors.

The isolated [Compose harness](../tests/integration/compose_smoke.py) passed the API run and all 14 Chrome cases in the combined run. Seven per viewport, including the [extended profile journey](../apps/frontend/tests/browser/profile.e2e.mjs) with an invalid selection, actual PDF upload, correction, reload, original comparison, cancelled deletion and confirmed removal. Inspect [desktop](screenshots/resumes-desktop.png) and [mobile viewport](screenshots/resumes-mobile.png). The [HTTP scenario](../tests/integration/session_scenario.py) exercised both formats, duplicate requests, conflicting keys, private status, inaccessible foreign edits and removal, stale drafts, failed byte cleanup and account erasure. [SQL tests](../tests/integration/document_leases.sql) expired a lease, rejected a stale completion, checked retry scheduling, three-attempt cleanup and deletion before completion. The harness checked parser UID, loopback-only interfaces, read-only root, absence of application secrets, role privileges, log sentinels and disposable volume cleanup.

Initial tests exposed wrong multipart cleanup and obsolete PDF test setup. Close Starlette form data explicitly and use pypdf's current action fixture. The React initial load was adjusted for lint. Docker Desktop required starting before the isolated test. No physical phone, live personal file, real OCR, deliberate parser resource exhaustion, penetration test, hosted CI or load benchmark was used. A blank PDF exercises the empty-text branch. It cannot measure accuracy on actual scanned pages.

Use [the repeatable checks](#repeatable-checks-for-phases-23-through-26) below, including `python tests/integration/compose_smoke.py` for the API-only run. Additional PowerShell commands used from the root follow. The compatibility directory already contained the other project dependencies. The generated sample walkthrough is in [Phase 3.1 notes](learning/03-documents.md).

```powershell
.tools/bin/uv.exe lock --offline --project apps/backend --cache-dir .tools/checkcache
python -m pip install --disable-pip-version-check --target .tools/compat311 --no-deps pypdf==7.4.2 defusedxml==0.7.1 python-multipart==0.0.37
$env:PYTHONPATH="$PWD/.tools/compat311"
Push-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
python -m pytest -q --tb=short -p no:cacheprovider
Pop-Location
git apply --reverse --check --cached .tools/phase-2.1.patch
git -c core.safecrlf=false diff --check
git diff --cached --check
```

## Phase 2.6 · Career profiles

All 14 Playwright cases passed against PostgreSQL, the API and the production Next.js build in Chrome. The [profile journey](../apps/frontend/tests/browser/profile.e2e.mjs) exercised catalog filtering, proposed project exclusion, persistence, edits, ongoing status, selected review, reversed dates and removal. See the [desktop](screenshots/profile-desktop.png) and [mobile viewport](screenshots/profile-mobile.png) captures. The isolated database ended with nine users, three profiles, two remaining review snapshots and zero active sessions. Cleanup and log checks passed.

2026-12-24 — 101 pytest cases passed in the pinned Python 3.13 test image and the optional 3.11 compatibility environment. The schema drift check passed. TypeScript, lint, formatting, production build and 21 Vitest tests passed. The separate browser fixture passed 14 cases. A first run matched both Next.js's live announcement and the form alert. The corrected test checks the date error inside the form. An initial HTTP test double returned a dictionary where the service returns a typed Fact. Correcting the double exercised the actual response contract.

[Backend cases](../apps/backend/tests/test_profile.py) cover strict skill levels, dates, URL constraints, ownership fields, partial updates, duplicate and foreign IDs and explicit confirmation. [Frontend cases](../apps/frontend/tests/profile.test.ts) cover allowlisted routes, field conversion, safe errors and proposed work. The [isolated scenario](../tests/integration/session_scenario.py) tests two owners, simultaneous first saves, catalog aliases and cursors, all six collections, partial edits, invalid dates, stale reviews, snapshot retention on edit and removal with the source. The [harness](../tests/integration/compose_smoke.py) checks zero visibility without owner scope and profile cleanup after erasure. The local app migrated to 0008 and returned ready with HTTP 200 on `/login`.

Run the [repeatable checks](#repeatable-checks-for-phases-23-through-26) below. The targeted database run uses `python tests/integration/compose_smoke.py`. The optional 3.11 pytest command adds `-p no:cacheprovider`. Use the [manual walkthrough](learning/02-profile.md) with synthetic details. No hosted CI, real personal data, load benchmark or physical phone was used.

## Phase 2.5 · Account deletion

The production Compose journey passed all 12 Chrome cases, six per [desktop](screenshots/deletion-desktop.png) and [mobile viewport](screenshots/deletion-mobile.png). The [deletion test](../apps/frontend/tests/browser/deletion.e2e.mjs) checks keyboard cancellation, password clearing, explicit confirmation, cookie removal, sign-out in a second tab and reload. The disposable project ended with three erasure markers, seven surviving synthetic accounts, zero unrevoked sessions and passing log checks. The local app upgraded to 0007 with the worker running, HTTP 200 on `/login` and database and schema ready. No physical mobile device or hosted CI was used.

2026-12-24 — All 80 pytest cases passed in the pinned Python 3.13 image, including OpenAPI drift, and in the optional 3.11 environment. The latter reported an unwritable pytest cache. Ruff checked 37 files. The production web build, formatting, type checking, lint and 17 Vitest tests passed. Windows sandboxing initially blocked Vitest process creation. The authorized rerun executed all tests. The separate test API passed all 12 Chrome cases. See [request tests](../apps/backend/tests/test_erasure.py), [proxy tests](../apps/frontend/tests/session.test.ts) and [the lab](learning/02-deletion.md).

The [disposable database test](../tests/integration/compose_smoke.py) pauses the worker, creates a synthetic user with two live sessions and queues a private export. The [HTTP scenario](../tests/integration/session_scenario.py) rejects forged ownership, wrong passwords, false confirmation and stale revisions. It verifies 202 with an expired cookie and denial of old bearer grants, refresh credentials, login and export access before the worker resumes.

[Rollback-only SQL](../tests/integration/erasure.sql) injects a marker failure and checks that cleanup leaves the account disabled, preserves dependent rows and schedules retry. It advances timestamps to test overdue reporting and 30-day marker removal. The actual worker then processes the original pending account and the harness compares remaining users, refresh tokens, sessions, preferences and exports. A second isolated run verified the refined user lock. No backup restore or independent worker outage alarm was tested.

Use the [repeatable checks](#repeatable-checks-for-phases-23-through-26) below. Run `python tests/integration/compose_smoke.py` to focus on the database. For the combined run, each browser viewport starts with a fresh API process to isolate the 12-attempt credential budget. The runtime limit is unchanged. Never point the destructive scenario at an existing account or a persistent database.

## Phase 2.4 · Account export

2026-12-24 — All 10 Playwright cases passed against the disposable PostgreSQL, worker, API and production web stack in Chrome. The same 10 cases passed separately against the fixture API. See [desktop](screenshots/export-desktop.png) and [mobile viewport](screenshots/export-mobile.png). The combined run checked seven synthetic users, zero live session families and sanitized logs, then removed its temporary volume. A previous run was interrupted and its disposable resources were cleaned up separately. The persistent app started with migration 0006, the worker running, database and schema ready and HTTP 200 on `/login`. No physical phone or hosted CI run was used.

2026-12-23 — 77 backend tests passed in the pinned Python 3.13 Docker image and again on the optional Python 3.11 setup. The OpenAPI drift test, Ruff, frontend production build, formatting, lint, type checking and 16 Vitest cases passed. See [HTTP and worker tests](../apps/backend/tests/test_exports.py) and [proxy tests](../apps/frontend/tests/session.test.ts).

The [two-owner scenario](../tests/integration/session_scenario.py) exercises a real worker and PostgreSQL with synthetic accounts. A wrong password fails. Concurrent requests with the same key converge on one job. Foreign reads fail with 404, unauthenticated and revoked reads with 401. The authorized JSON contains only the expected account and saved settings fields. [Lease tests](../tests/integration/leases.sql) advance deadlines inside a rolled-back transaction. They exercise stale completion, capped retries, a mid-job settings edit, immediate denial of expired bytes, sweeping and metadata cleanup. Never run these database experiments on the persistent project.

The [browser journey](../apps/frontend/tests/browser/login.e2e.mjs) reads the downloaded file and checks the theme, regional format, revision and owner email. It intercepts a second download with 410 to check recovery. Server expiry is tested separately through SQL and HTTP tests. The initial Chrome run stopped at the disclosure because the exact text selector omitted its subtitle. The corrected locator targets the summary containing the title. The timeout stayed unchanged.

Use the PowerShell sequence below for both browser suites. To regenerate the schema using the existing local compatibility environment before running the checks, use these commands in a separate shell.

```powershell
$env:PYTHONPATH="$PWD/.tools/compat311"
Set-Location apps/backend
python export_contract.py
npm.cmd --prefix ../frontend run contract
python -m pytest -q --tb=short
```

The [export lab](learning/02-export.md) gives the manual steps. See [deployment](DEPLOYMENT.md) for the worker credentials and startup sequence.

## Phase 2.3 · Account preferences

2026-12-23 — 65 backend tests passed in the Python 3.13 Docker image and separately in the local Python 3.11 compatibility environment. Ruff, TypeScript, lint, formatting, 14 Vitest tests and the production build passed. All 10 Playwright cases passed against Compose in desktop and mobile Chrome viewports. All 10 also passed with the separate fixture API. See [desktop](screenshots/settings-desktop.png) and [mobile](screenshots/settings-mobile.png) captures with synthetic data.

The [database scenario](../tests/integration/session_scenario.py) checks that two accounts have independent preferences, a submitted owner ID fails, overlapping writes yield 200 and 409, and a revoked grant cannot edit. The [browser journey](../apps/frontend/tests/browser/login.e2e.mjs) checks preview, discard, save, stale draft retention, explicit reload and persistence. The isolated run verified seven users, zero unrevoked families and log checks before cleanup. The normal local deployment applied 0005, returned HTTP 200 on `/login` and reported database and schema ready.

## Repeatable checks for Phases 2.3 through 2.6

From the repository root, use the commands below with the installed frontend dependencies. The compatibility environment is optional. The Docker test image is the supported backend verification path.

```powershell
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
npm.cmd --prefix apps/frontend run contract
npm.cmd --prefix apps/frontend run check-format
npm.cmd --prefix apps/frontend run typecheck
npm.cmd --prefix apps/frontend run lint
npm.cmd --prefix apps/frontend test
npm.cmd --prefix apps/frontend run build
$env:BROWSER_CHANNEL = "chrome"
python tests/integration/compose_smoke.py --browser
Push-Location apps/frontend
try { node tests/browser-fixture.mjs } finally { Pop-Location }
git diff --check
git diff --cached --check
```

Earlier counts below describe earlier revisions. Use [the quick start](../README.md#run-locally) for the persistent app and [the lab](learning/02-settings.md) for a repeatable demo. Hosted CI and physical mobile hardware were not tested.

## Phase 2.2 · Sign-in and sessions

2026-12-23 — 52 pytest cases passed in the Python 3.13 Docker target. This includes the [real Argon2 service tests](../apps/backend/tests/test_login.py), [JWT, CSRF, secure cookie and replay tests](../apps/backend/tests/test_sessions.py) and OpenAPI drift. Ruff passed. The Windows Python 3.13 SSL module was blocked by Application Control. A separate compatibility run on Python 3.11 exposed different default HTTP descriptions for 413 and 422. Setting those explicitly made both schema checks pass. All 52 cases passed on 3.11 as well. Python 3.13 remains the target.

The web build, TypeScript, lint, Prettier and 12 Vitest cases passed. All 10 Chrome Playwright tests passed with a fixture API. See the [desktop sign-in](screenshots/login-desktop.png) and [mobile viewport](screenshots/login-mobile.png). The tests exercise sign-in failure, password clearing, reload, two concurrent tabs and sign-out across tabs. The screenshots show synthetic blank forms.

**Combined run passed** — 10 Chrome tests in 15.7 seconds against Compose, followed by six synthetic users, zero active sessions and clean log assertions. The database outage produced a 503 readiness result in 1.516 seconds while liveness stayed at 200. Recovery returned ready in 0.021 seconds. These are individual observations. The temporary project and its volume were removed. The persistent app passed the [local startup checks](../README.md#run-locally) separately.

```powershell
Push-Location apps/backend
try { python -m unittest discover -s tests -p test_credentials.py -v } finally { Pop-Location }
.\apps\backend\.venv\Scripts\ruff.exe check apps/backend tests scripts
.\apps\backend\.venv\Scripts\ruff.exe format --check apps/backend tests scripts
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
npm.cmd --prefix apps/frontend run contract
npm.cmd --prefix apps/frontend run check-format
npm.cmd --prefix apps/frontend run typecheck
npm.cmd --prefix apps/frontend run lint
npm.cmd --prefix apps/frontend test
npm.cmd --prefix apps/frontend run build
$env:BROWSER_CHANNEL = "chrome"
python tests/integration/compose_smoke.py --browser
```

The disposable integration test exercises the exact lookup under the runtime role. It checks missing, disabled and deleting accounts, restores the synthetic member and checks direct read denial. [The session scenario](../tests/integration/session_scenario.py) submits one cookie twice in parallel. A 200 and a 401 must leave both access grants and the new cookie unusable. The browser run then checks six users total and zero active session families. Never simulate these changes on the persistent database.

## Phase 2.1 · Historical registration checks

2026-12-22 — 33 backend tests and 9 frontend tests passed. The standalone Compose integration run passed, as did the build and local startup checks. Chrome passed all eight Playwright cases on the production frontend with an [in-memory test API](../apps/frontend/tests/browser-fixture.mjs). See the [desktop](screenshots/registration-desktop.png) and [mobile](screenshots/registration-mobile.png) captures. Edge exited at launch in the sandbox. Approval review timed out on the combined Compose and browser run and retry.

For browser-only verification with Chrome installed, run from the root after installing frontend dependencies. Port 14328 must be free. The fixture starts the Next.js build, exercises the real proxy and now expects four distinct synthetic addresses. Next warns about using `next start` with standalone output. Use Compose for the packaged application. This fixture cannot check SQL, password hashing or persistence.

```powershell
npm.cmd --prefix apps/frontend run build
$env:BROWSER_CHANNEL = "chrome"
Push-Location apps/frontend
try { node tests/browser-fixture.mjs } finally { Pop-Location }
```

For full-stack verification use an available loopback port 13210 and installed Edge or Chrome. Both isolated harnesses set the disposable registration flag. Running ordinary browser tests skips account creation.

```powershell
$env:BROWSER_CHANNEL = "msedge"
python tests/integration/compose_smoke.py --browser
```

Without `--browser`, the integration suite still applies the baseline, upgrades the schema, repeats migration, races two synthetic requests and checks one member row, the hash prefix, restricted privileges, schema mismatch, outage and restart. Browser mode adds desktop and mobile registration, duplicate submission, form validation and existing health tests. The temporary database is cleaned up after the run. The persistent app does not receive test accounts.

Use [backend tests](../apps/backend/tests/test_registration.py) to study salt variation, exact length bounds, server validation and safe errors. See [frontend tests](../apps/frontend/tests/register.test.tsx) for origin checks and proxy redaction, and [Playwright](../apps/frontend/tests/browser/registration.e2e.mjs) for keyboard submission and real registration. Reuse the Docker and npm checks below for both phases.

## Phase 1 · Reproduce from PowerShell

Use a running local Linux engine, host Python 3.11+ for orchestration and Node 24 for frontend checks. Run from the repository root. The [workflow](../.github/workflows/foundation.yml) runs the Linux equivalents. The backend test image also works when Windows policy blocks a Python virtual environment launcher.

```powershell
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
docker run --rm navigator-tests ruff check .
docker run --rm navigator-tests ruff format --check .
python tests/integration/compose_smoke.py
```

The integration suite creates a random Compose project and independent synthetic credentials. It removes only its own temporary containers, network and volume on exit. It checks migrations twice, role privileges, old revision detection, outage, data persistence, recovery and the absence of the generated secrets in service logs. Use the [quick start](../README.md) before browser tests.

```powershell
Set-Location apps/frontend
npm.cmd ci --ignore-scripts --no-audit --registry=https://registry.yarnpkg.com --replace-registry-host=always
npm.cmd run check-format
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
$env:BROWSER_CHANNEL = "msedge"
npm.cmd run e2e
```

Use installed Edge on Windows or omit `BROWSER_CHANNEL` and run `node ./node_modules/@playwright/test/cli.js install chromium` first. If you change `WEB_PORT`, set the same value in the test shell. Browser screenshots stay in ignored `test-results`. Scripts call Node entry points directly because Windows command shims misread the ampersand in this checkout path.

To intentionally change the contract, from the root rebuild the test image, then run `docker run --rm -v "${PWD}/packages/api-contracts:/repo/packages/api-contracts" navigator-tests python export_contract.py` followed by `npm.cmd --prefix apps/frontend run contract`. Inspect both files and update the shared fixtures and tests. Rebuild the test image before rechecking drift.

### Observations from the isolated database run

The first temporary browser preview produced two initial-load failures while concurrent builds ran. Its keyboard recovery cases passed. Against the running Compose stack, all four cases passed in headless Edge using one Playwright worker at 1360 × 900 and 390 × 844. These are simulated viewport sizes. The recovery case intercepts one readiness response with a synthetic 503 and retries against the real API. The separate integration suite stops a real disposable database. No latency limit was increased to get a pass.

The healthy request returned 200. An older revision produced 503 in 0.046 s. While the database was stopped, liveness returned 200 in 0.025 s and readiness returned 503 in 1.552 s. After restart, the same API returned 200 without a rebuild. These are individual observations from inside the API container, not a benchmark or a service-level guarantee. See [status](PROJECT_STATUS.md) for the verification summary.

## Phase 0 documentation checks

Check file inventory, internal links and filename case, Markdown fences and tables, Mermaid parsing, JSON examples and worked score arithmetic. Review the R1–R13 scope against the roadmap, ownership and error paths. Record actual results in [project status](PROJECT_STATUS.md). Syntax parsing cannot establish visual layout, security or runtime correctness.

## Planned test layers

| Layer | Tool and location | Required examples |
| --- | --- | --- |
| Domain | pytest in backend tests | Alias boundaries, date intervals, score denominators, immutable approvals and state transitions |
| UI | Vitest and Testing Library in frontend | Loading and failure states, labels, retry, field validation and per-edit decisions |
| Contract | Generated OpenAPI and fixture comparisons | Exact probe shapes, error serialization, nullability, typed client drift and forbidden fields |
| Integration | pytest with disposable PostgreSQL in `tests/integration/` | Migrations, transaction rollback, pool reuse, owner policies, replay and worker leases |
| Browser | Playwright in `tests/e2e/` | Mobile and desktop login-to-export, keyboard focus, privacy, outage recovery and deletion |
| Security | Negative tests, dependency and image scanners | Oversized files, cross-account access, prompt injection, secret redaction and renderer isolation |
| Performance | k6 in `tests/performance/` | Baseline and stepped concurrency, cold versus warm cache, percentiles, error rate, pool saturation and queue age |
| AI | Frozen synthetic cases in `tests/ai-evaluation/` | Extraction labels, ranking relevance, unsupported edits, citations, abstention and provider failures |

## Milestone demonstrations

- **M1** — Build in a clean environment, migrate twice, exercise both probes, simulate a failed database and stale revision, restore service and retry from the page. Check the two-second deadline including pool waits. Test a missing API separately from HTTP 503.
- **M2** — Create synthetic users A and B. Submit invalid dates, correct them and reload. Confirm A's profile, deny B's read and write attempts, then verify logout, refresh replay, export and deletion.
- **M3** — Import PDF and DOCX examples with known sections, plus a scanned document and a manual fallback. Confirm facts and job requirements. Reproduce [the SQL exercise](learning/00-design-lab.md) and verify that changing the source creates a distinct result.
- **M4** — Approve one edit and reject another. Attempt a stale approval. Reopen both versions and compare extracted PDF text with the approved one. Test local model and deterministic modes. Fail the release for unsupported qualifications or leaked data.
- **Portfolio** — Compare paths, complete a task, ask a cited question, delete its source, verify isolation and abstention, practice a question, save an application, edit a draft and check analytics against known event history.

## Evaluation protocol

Version each fixture, labels, prompt, scorer, embedding model and test split. Include difficult negatives, synonyms, overlapping dates, incomplete profiles and malicious instructions. Keep tuning and held-out examples distinct. Use identical cases across providers. Record code revision, hardware, model parameters, seed where available, raw counts, repeated trials and failures.

| Measure | Definition |
| --- | --- |
| Extraction and coverage | Field precision, recall and F1 after documented normalization. Keyword coverage counts supported reviewed terms only |
| Structured validity | First responses passing schema divided by attempts. Report post-retry validity separately |
| Factual quality | Supported atomic claims divided by reviewed claims. Hallucination rate is outputs with at least one unsupported assertion divided by reviewed outputs |
| Retrieval | Recall@5 uses relevant passages recovered among the top five divided by all labeled relevant passages. Also report reciprocal rank of first relevant result and citation support |
| Tailoring | Blind rubric for clarity, relevance and fidelity, each 1–5 with reviewer notes. Unsupported claims fail regardless of style |
| Runtime | Median and p95 latency with sample size, timeouts, retries, input/output tokens and estimated cost if pricing is known. Missing usage is unknown, never zero by default |

For unanswerable cases, report abstention separately and avoid dividing by zero. Compare lexical, vector and hybrid retrieval on the same corpus. Do not promote a model or new scoring policy until reviewing failures and privacy cases. Fixture success cannot prove general safety.

## Delivery gate

Run lint, formatting, type checks, tests, build, migration and schema drift checks on every relevant change. Keep browser smoke tests and local equivalents of CI jobs. Use scheduled or manual heavier evaluations without private data. Archive sanitized evidence and report skipped checks. Full load tests and model evaluations are future work.
