# Phase 2.6 lab · From a draft to a reviewed career fact

**Goal** — Explain who owns a fact, what version was reviewed and how a proposed project stays out of qualifications. Start with the [settings revision lesson](02-settings.md) and [account deletion lab](02-deletion.md) if you need a refresher.

## 1 · Try it in the browser

1. [Sign in locally](http://127.0.0.1:3210/login) with a disposable synthetic account. Open **Career profile**, enter **Alex Example** and add **Backend developer, Data analyst** as target roles. Save the profile.
2. Choose **Manage skills**. Search for **postgres**, choose **PostgreSQL** and set a self-rating of 3. Save. Try adding the same skill twice. Expect a duplicate warning even when you search using another spelling.
3. Add a project named **Campus planner**. Leave the status **Proposed**. Write “Design a timetable for study groups.” Open **Review**. Predict which checkbox is disabled before you look.
4. Select PostgreSQL and confirm. Reload, reopen the profile and find the saved review number. The proposed project is still in Projects and cannot support a qualification.
5. In this fictional example, development has now begun. Edit the project to **Ongoing** and change the sentence to “Building a timetable for study groups.” Review both entries. Check the status in the [desktop](../screenshots/profile-desktop.png) or [mobile](../screenshots/profile-mobile.png) example. Confirmation never changes Ongoing into Completed.
6. Edit the project again. Its current badge returns to **Awaiting review**. Its older snapshot keeps the original wording. Only mark an entry confirmed if you can support the exact claim.

## 2 · Count the revisions

Assume a fresh profile and no other changes. Compare this with the UI's numbered reviews.

| Event | Profile revision | Latest saved review |
| --- | ---: | ---: |
| First read | 0 | None |
| Save Alex's overview | 1 | None |
| Add PostgreSQL | 2 | None |
| Add the proposed project | 3 | None |
| Confirm the skill alone | 4 | 1 |
| Change the project to ongoing | 5 | 1 |
| Confirm both selected entries | 6 | 2 |

A revision guards a write against stale input. A review number identifies a saved selection. A failed request changes neither number.

## 3 · Follow the project through the implementation

| Layer | File and method | What to notice |
| --- | --- | --- |
| React | [career-fields.tsx](../../apps/frontend/src/app/login/career-fields.tsx) · `parseEntry` | HTML submits text. Convert numeric ratings and empty optional fields before sending JSON. A date check gives immediate feedback. |
| TypeScript | [career.tsx](../../apps/frontend/src/app/login/career.tsx) · `save` | Use generated OpenAPI types, a bearer header and the current revision. The client waits for the server's saved state. |
| Next.js | [session-proxy.ts](../../apps/frontend/src/app/api/v1/session-proxy.ts) | Allow listed collections, verbs and identifiers. Never forward an arbitrary user-provided destination. |
| FastAPI | [router.py](../../apps/backend/app/profile/router.py) | Validate the transport, including the quoted If-Match header on create and delete. The API derives ownership from the session. |
| Pydantic | [schemas.py](../../apps/backend/app/profile/schemas.py) | Each collection has a model. A partial edit must still produce a valid complete fact. |
| Domain logic | [service.py](../../apps/backend/app/profile/service.py) · `reviewed` | Reject a stale revision, duplicate IDs, another owner's IDs and proposed projects. The disabled checkbox is only a convenience. |
| PostgreSQL | [store.py](../../apps/backend/app/profile/store.py) and [migration 0008](../../apps/backend/migrations/versions/0008_profiles.py) | A single transaction locks the profile, advances its revision, stamps selected entries and copies them into a numbered snapshot. |

## 4 · Learn by breaking a rule

**Two tabs.** Open the same profile in two tabs. In both, edit the overview. Save in A, then in B. B receives 409. Its draft remains on screen until you explicitly reload or cancel. Copy any changes you want to preserve before reloading. A silent overwrite would lose A's work.

**Date puzzle.** An education entry starts in April 2024. A PATCH contains only an end date in April 2023. Why would validating the PATCH alone miss the error? The starting date lives in the database. The service merges the proposed fields with the original, then validates the entire record. Find the exercise in [test_profile.py](../../apps/backend/tests/test_profile.py).

**Ownership puzzle.** Another account knows the project UUID. What stops it from confirming the project? Its authenticated transaction cannot load the other owner's row, and the review function checks that every ID belongs to the scoped profile. Read [the two-owner test](../../tests/integration/session_scenario.py) and [the Chrome journey](../../apps/frontend/tests/browser/profile.e2e.mjs).

## 5 · Interview practice

**Why keep a snapshot if the current fact already has a confirmation timestamp?** A timestamp records when a user approved something. A snapshot also records what they approved. Later edits cannot silently change the evidence behind an earlier review. Explicit source removal purges linked reviews.

**Recall check** — What prevents duplicate catalog claims? Which revision does the first save send? Can a confirmed ongoing project be described as completed?

**Answers** — A unique owner and skill ID pair, revision zero, and no. Continue with [the interview notes](INTERVIEW_PREP.md) and [storage trade-offs](../decisions/0007-career-profile.md).

Official references include [PostgreSQL row security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html), [transaction-local configuration](https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-ADMIN-SET), [JSONB containment](https://www.postgresql.org/docs/18/datatype-json.html#JSON-CONTAINMENT), [Pydantic validators](https://docs.pydantic.dev/latest/concepts/validators/) and [Next.js dynamic routes](https://nextjs.org/docs/app/api-reference/file-conventions/dynamic-routes).
