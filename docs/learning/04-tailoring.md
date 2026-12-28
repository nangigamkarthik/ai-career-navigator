# Phase 4.1 · From comparison to reviewable suggestions

**Goal** — Explain why a useful model response can be much smaller than a finished resume. Trace one suggestion through the system and predict what happens if two browser tabs disagree.

## 1 · Create synthetic evidence

Use the [matching lab](03-matching.md). Confirm Python and an ongoing Reporting project described as “Built a SQL report.” Select both in the comparison. Keep Docker as a preferred requirement with no supporting fact. Open the saved comparison under **Job matching**. Choose **Create suggestions** with the AI checkbox off.

Predict which three terms can appear. Python appears in the skills summary. SQL appears in the project description. Docker stays out of the draft. Only explicitly selected skill entries go into the summary. An ongoing project keeps its status.

## 2 · Follow the request

1. [React](../../apps/frontend/src/app/login/tailoring.tsx) creates an idempotency key. A retry after a lost response can reuse it. The browser sends the comparison ID, classic template and mode. It cannot supply proposed text.
2. The [proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) checks the route, origin, bearer and body. The [FastAPI router](../../apps/backend/app/tailoring/router.py) validates the typed request. The [service](../../apps/backend/app/tailoring/service.py) checks that the saved sources are still current and owned by the session.
3. [prepare](../../apps/backend/app/tailoring/propose.py) builds the cited suggestions. For an ongoing project the proposed bullet reads “Reporting (ongoing) — Built a SQL report.” Both the name and status come from the confirmed project. The comparison determines relevance. It never supplies new achievements.
4. [PostgreSQL](../../apps/backend/migrations/versions/0011_tailoring.py) stores the work and the API returns 202. The [worker](../../apps/backend/app/tailoring/worker.py) claims a lease and releases the database connection before ranking. A conditional update accepts only the current attempt.
5. The browser polls for readiness and shows original text, suggestions, citations and decisions. Reload and reopen the comparison to see the saved review. Accepting a suggestion leaves the profile and file unchanged. Final version creation is a separate ticket.

## 3 · Understand the model boundary

The [gateway](../../apps/backend/app/tailoring/gateway.py) uses a versioned prompt and [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs). A model can choose an order, while server code owns every word. A JSON schema checks shape and types. A second check verifies meaning.

Suppose Python and SQL are required and Docker is preferred. All three have confirmed skill entries for this exercise.

| Returned order | Expected outcome | Why |
| --- | --- | --- |
| `[1,0,2]` | Accept | Swaps two equally ranked skills |
| `[2,0,1]` | Fall back | A preferred skill moved before required skills |
| `[0,0,2]` | Fall back | Duplicate index and a missing skill |
| `[0,1,3]` | Fall back | Index 3 has no evidence |
| A valid order with an extra summary field | Fall back | Extra model-authored sentences are forbidden |

With at least two confirmed skills, try the checkbox on a **new** comparison while no model is configured. Predict the warning. Rules still produce a draft. Only enable local ranking on a trusted offline installation. See [deployment](../DEPLOYMENT.md).

## 4 · Debug a stale decision

Open the same review in two tabs. Accept the summary in A, then reject it in B without refreshing. A commits revision 2. B still presents revision 1, so the server returns 409. Choose **Check again** to reload before deciding. An idempotency key protects creation, a lease protects worker completion and a revision protects the human decision.

## 5 · Interview practice

**Question** — Why can a valid fact ID still accompany a hallucination?

**Answer** — The ID can refer to a real Reporting project while the sentence invents a 40% improvement. Here the model has no sentence field and the application constructs the proposed bullet from the selected fact. A human must still check that the original claim is true.

**Recall** — Which component decides priority? What happens to a rejected suggestion? Which input can cause a 409 after a profile edit? The reviewed comparison supplies priority. Rejection preserves original wording. A changed or unconfirmed selected claim invalidates the old review. Reconfirming identical content can advance a fact revision without changing the evidence.

Inspect [gateway tests](../../apps/backend/tests/test_tailoring.py), [two-account checks](../../tests/integration/session_scenario.py) and [the browser exercise](../../apps/frontend/tests/browser/profile.e2e.mjs). Read the [decision record](../decisions/0010-factual-proposals.md) and [OWASP guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) for the underlying design trade-offs.
