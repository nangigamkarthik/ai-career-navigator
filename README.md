# AI Career Navigator & Resume Tailor

**Phase 6.5 · Mock interviews** — Open **Job matching → Mock interview** with a confirmed posting. Practice technical, behavioral, HR or project questions, review the phrases matched by local checks and resume your preparation plan. [Step-by-step lab](docs/learning/06-practice.md) · [Interview notes](docs/learning/INTERVIEW_PREP.md).

**Phase 6.4 · Interview scheduling** — Choose **Job matching → Application tracker**, select a tracked job and click **Add round**. Schedule multiple rounds, save preparation notes and review upcoming interviews. [Try the walkthrough](docs/learning/06-interviews.md).

**Phase 6.3 · Resume links** — Select an application under **Job matching → Application tracker**, then **Link resume** to choose and preview an approved version for the same posting revision. [Follow the example](docs/learning/06-resume-links.md).

**Phase 6.2 · Follow-ups** — Open a tracked application and select **Edit details** to save a contact, notes, application date and one reminder. [Try the walkthrough](docs/learning/06-details.md).

**Phase 6.1 · Application tracker** — In **Account settings → Job matching**, confirm a posting, open **Application tracker** and select **Track job**. Use the board or table to record progress manually. [Try the walkthrough](docs/learning/06-tracker.md).

**Phase 5.5 · Career assistant** — Open **Account settings → Job matching → Career assistant**. Check a confirmed skill or find mentions in reviewed records with numbered excerpts. [Try the example](docs/learning/05-assistant.md).

**Phase 5.4 · Saved learning plans** — In **Account settings → Career paths**, compare two paths using a review with confirmed skills, then choose **Save learning plan**. Tick an exercise, reload and reopen the plan to verify progress. [Follow the walkthrough](docs/learning/05-roadmaps.md).

**Phase 5.3 · Career paths** — Confirm skills in Career profile, open **Account settings → Career paths** and compare two example checklists. Each card shows reviewed evidence, gaps and one suggested practice project. [Try a worked example](docs/learning/05-career-paths.md).

**Phase 5.2 · Local semantic search** — Open **Job matching → Search evidence → Search method** to compare Keywords, Related meaning and Hybrid. To enable the optional CPU model on a new clone, run `python apps/backend/app/retrieval/model.py` from the repository root before starting Compose. [Setup](docs/DEPLOYMENT.md) · [Experiment and study notes](docs/learning/05-semantic.md). Keywords work without a model.

**Phase 5.1 · Private evidence search** — [Sign in](http://127.0.0.1:3210/login), open **Job matching → Search evidence**, then try **Postgres**. Filter by source and open **Source details** to check the excerpt. [Walkthrough and benchmark](docs/learning/05-search.md).

**Phase 4.2 · Approved resumes** — [Sign in](http://127.0.0.1:3210/login), open **Job matching** and select a comparison. Choose **Create suggestions**, review every edit, then **Approve and save version**. Reopen versions on that comparison and choose **Download PDF**. [Follow the guided exercise](docs/learning/04-approval.md). Classic supports a limited Latin character set. Keep a local copy before deleting linked sources.

**Phase 3.2 · Job matching** — [Sign in](http://127.0.0.1:3210/login), confirm facts in **Career profile**, then open **Job matching**. Paste an authorized posting, review the suggested terms and compare selected facts with optional reviewed resume text. [Try the worked example](docs/learning/03-matching.md). The estimate describes evidence coverage and cannot predict shortlisting.

A local-first career workspace for turning verified experience into job-specific resumes. The first release will let someone see which requirements they can support, correct the evidence, and approve each change before export.

**Phase 3.1 · Resume intake** — [Sign in](http://127.0.0.1:3210/login) and choose **Resumes**. [Create synthetic samples](docs/learning/03-documents.md), upload a text PDF or DOCX up to 5 MiB, review extracted sections and save a private correction. Reopen the draft to compare the original. Use **Enter manually** for a scan. Account export v1 still covers account and settings only.

**Phase 2.6 · Career profile** — [Sign in](http://127.0.0.1:3210/login) with a synthetic account and choose **Career profile**. Save an overview, then add skills, projects, education, work or internships, certifications and achievements. Select only supportable entries in **Review**. Proposed projects stay in planning. See [the walkthrough](docs/learning/02-profile.md).

[Desktop profile](docs/screenshots/profile-desktop.png) · [Mobile profile](docs/screenshots/profile-mobile.png)

## Learn while building

Use the [six-page study guide](output/pdf/Career-Navigator-Study-Guide.pdf) or its [linked Markdown version](docs/learning/REVIEW.md) to review Phases 0 through 2.3. Try the [two-tab settings experiment](docs/learning/02-settings.md), [follow a private export](docs/learning/02-export.md) and [trace account deletion](docs/learning/02-deletion.md).

Follow [registration from form to database](docs/learning/02-registration.md), then [trace session rotation](docs/learning/02-login.md). The [isolated test suite](docs/TESTING.md) creates disposable synthetic accounts.

Start with the [learning path](docs/learning/README.md), then follow a [real request through the code](docs/learning/01-request-walkthrough.md) and practice with the [interview notes](docs/learning/INTERVIEW_PREP.md).

## Read the design

| Question | Authoritative document |
| --- | --- |
| Who benefits, and what counts as a useful release? | [Product requirements](docs/PRODUCT_REQUIREMENTS.md) |
| What runs locally and why? | [Stack](docs/TECH_STACK.md) · [Decision record](docs/decisions/0001-local-monolith.md) |
| Where should a change live? | [Architecture and repository layout](docs/ARCHITECTURE.md) · [Agent instructions](AGENTS.md) |
| What crosses each boundary? | [API contracts](docs/API_DESIGN.md) · [Database model](docs/DATABASE_DESIGN.md) |
| How do we avoid invented qualifications and leaks? | [AI and retrieval](docs/AI_ARCHITECTURE.md) · [Threat model](docs/SECURITY.md) |
| How will we prove it works? | [Testing](docs/TESTING.md) · [Deployment](docs/DEPLOYMENT.md) |
| What comes next? | [Roadmap](docs/ROADMAP.md) · [Backlog](docs/TASKS.md) · [Changelog](docs/CHANGELOG.md) |

## Run locally

Use PowerShell from the repository root with Python 3.11+ and Docker Compose v2.24+ or v5 on a running local Linux engine. The first build downloads pinned images and dependencies. No paid account, model, host database or host Node installation is required for the page.

```powershell
docker version
$cfg = python scripts/configure.py
docker compose --env-file $cfg config --quiet
docker compose --env-file $cfg up -d --build --wait --wait-timeout 100
```

Open [System status](http://127.0.0.1:3210). Expand a row to inspect its purpose and endpoint. Check [liveness](http://127.0.0.1:3210/api/v1/health/live) and [readiness](http://127.0.0.1:3210/api/v1/health/ready) directly. The setup script prints only the path to reusable private credentials outside the checkout. In a fresh terminal, run the assignment to `$cfg` again. Use `docker compose --env-file $cfg stop` to pause this project without deleting data.

For Linux use `cfg=$(python3 scripts/configure.py)` and pass `--env-file "$cfg"`. See [deployment](docs/DEPLOYMENT.md) for recovery and [testing](docs/TESTING.md) for verification.

Use synthetic examples during development. Keep private files and credentials outside the repository, including its Git history and any synced project directory. No automatic applications, outreach or remote AI calls.
