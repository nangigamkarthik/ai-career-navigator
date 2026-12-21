# Development roadmap

Estimates are focused solo development days including study, testing and documentation. They are planning ranges, not delivery commitments. Re-estimate after each working increment. Dependencies refer to exit gates. Complete each phase with an integrated demonstration, updated [status](PROJECT_STATUS.md), test evidence, learning notes, backlog and changelog. Apply the [definition of done](../AGENTS.md) to every feature.

| Phase and objective | Depends on · effort | Work and deliverable | Acceptance and required evidence |
| --- | --- | --- | --- |
| 0 · Plan | Empty repository · 1–3 days | Scope R1–R13, design components, data, APIs, security, study plan and tickets | Required docs present, links and Mermaid syntax checked, MVP traceable to tests, no product code |
| 1 · Foundation | 0 · 4–7 days | Lock dependencies, build web, API, PostgreSQL, migrations, Compose and CI | [M1](TASKS.md) passes from a clean checkout, outage and recovery demonstrated |
| 2 · Verified profile | 1 · 8–14 days | Identity, sessions, settings, account rights, basic job worker, structured profile, confirmation | Two-user isolation, token replay, concurrent edits, export and erasure tests. Reload recovers facts |
| 3 · Intelligence | 2 · 12–20 days | Private uploads, isolated worker, editable extraction, job review, normalization and scores | Synthetic PDF, DOCX and manual input reach explainable comparison. Reject unsafe inputs and test duplicate jobs, aliases and empty denominator |
| 4 · Tailoring MVP | 3 · 10–18 days | Local model strategy, factual checks, diff review, immutable versions and PDF | R1–R6 journey passes with and without model. Test fabricated claims, stale decisions, safe rendering and PDF text order |
| 5 · Navigation and retrieval | 4 · 12–22 days | Career catalog, tasks, embeddings, owner-filtered hybrid retrieval, assistant and semantic evidence | Compare paths, update progress, verify resources, test abstention, retrieval metrics, citation validity and zero cross-account results on fixture suite |
| 6 · Application workflow | 5 · 12–22 days | Interviews, tracker, history, editable outreach, analytics, additional document formats | Board and table agree after filtering and edits. Check small samples, draft grounding, no outbound sends, export isolation and authorization |
| 7 · Evaluation and scale | 6 · 7–14 days | Benchmark adapters, add telemetry, evaluate queue and caching needs, tune bottlenecks | Reproducible evaluation report with baselines and limitations. Test retry budgets, overload recovery and redacted metrics. Record decisions even if no new infrastructure is warranted |
| 8 · Release review | 7 · 7–14 days | Threat review, scans, CI gates, load and accessibility testing, restore rehearsal | Publish local evidence of real results. No known critical defects, all core end-to-end journeys pass, rollback and restore demonstrated |
| 9 · Demonstration | 8 · 4–8 days | Local release, synthetic seed, demo script, screenshots, runbook, project description, interview walkthrough | Repeat setup on clean environment with no paid account. Verify claims against recorded tests. External deployment only after explicit approval |

## Milestone boundaries

**M1** proves browser-to-database connectivity and recovery. **M2** proves one user's confirmed facts stay private. **M3** reproduces a comparison from saved inputs. **M4** delivers the first complete resume journey. Phases 5–9 extend and validate that journey for the portfolio. Do not add an optional infrastructure tool solely to fill a phase.

Move minimum safety controls and tests into the phase that first exposes the risk. For example, introduce durable jobs for account exports, isolate parsing before accepting uploads, then measure and improve throughput in Phase 7. Phase 8 audits controls that should already be in use.
