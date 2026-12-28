# Interview prep · Explain decisions with evidence

**Current project summary** — The project has a local foundation with a typed frontend, Python API and PostgreSQL migrations. A disposable integration test verifies the API stays live and reports failed readiness during a database outage. Resume intelligence and AI workflows are planned. Explain your own contribution accurately, including where you used coding assistance.

## Phase 1 · Practice with evidence

See also [Phase 2 registration](02-registration.md) for the first identity feature.

| Question | Answer and follow-up |
| --- | --- |
| Why can a live API be unready? | The process can answer HTTP while a database is offline. In the isolated test, live returned 200 and ready returned 503. Restarting the API cannot repair a database outage. |
| Why run migrations as a separate service? | A one-shot process can use a more privileged identity and finish before serving requests. Multiple API replicas then avoid competing to change the schema. |
| What makes the migration repeatable? | Alembic records a revision. Running upgrade to the same head again leaves it at the same revision. This does not make arbitrary SQL safe to repeat. |
| Why validate a response in a TypeScript application? | Generated types catch many mistakes at compile time. The server may send an unexpected payload at runtime, so the proxy validates the status and fields. |
| What happens if a second refresh finishes first? | The page cancels earlier attempts and checks the abort signal before committing the result. This prevents stale UI updates. |
| How do you detect contract drift? | pytest compares generated OpenAPI to the saved JSON. CI regenerates TypeScript and checks the diff. Fixtures verify the actual behavior against examples. |

**Debugging story to rehearse** — An early connection attempt failed even though the API container had started. A later probe succeeded. Distinguish starting a container from opening a listening socket. Explain why the web service now waits for the API liveness check and why the page still needs retry behavior after startup. Find the evidence in [the walkthrough](01-request-walkthrough.md).

**Recall check** — Close the notes and sketch the response when SQL works but Alembic is behind. Expected answer is HTTP 503, database ok, schema error. Name one case that requires a real database test and one that can be mocked.

Only describe implementation and measured outcomes after they appear in [testing records](../TESTING.md).

## Quick recall

### Phase 2 · Account creation

| Interview prompt | Answer |
| --- | --- |
| Does creating a user prove who is using the app? | Registration creates a database record. Sign-in verifies a credential and creates a session. Email ownership requires a separate verification step. Only registration is implemented so far. |
| What protects two concurrent sign-ups? | Both clients can pass an application lookup. A unique email key and atomic insert guarantee at most one row. In the isolated test, one HTTP request got 201 and the other 409. |
| Can the database role promote a user? | The application can insert only ID, email key and password hash. PostgreSQL sets the default member role and the insert policy requires that role. The API has no update grant. |
| Why do the same passwords produce different hashes? | The library generates a fresh salt with every hash. Verification uses the stored algorithm settings and salt. |
| Why hash before starting the transaction? | Hashing is resource-intensive. Delaying connection checkout leaves the pool available for other requests. |
| What changes before opening registration to the internet? | Replace the revealing conflict response with a privacy-conscious verification flow, use HTTPS, tune a shared abuse-control policy and test it under load. |

**Practice** — Trace a 422 from the API to the form and explain why the form never displays a raw exception. Then describe how to prove the account is unchanged after a duplicate submission.

### General design questions

Cover the right column, answer aloud and then compare.

| Interviewer asks | Strong short answer |
| --- | --- |
| Why a modular monolith? | One developer can trace a request and commit related writes together. Separate modules preserve boundaries. Extract a service when measured scaling or isolation needs justify the operational cost. |
| What is the difference between validation and authorization? | A UUID can be valid syntax and still identify another person's resume. Check both shape and ownership. |
| Why version the profile and the job? | A score depends on both inputs and the scoring policy. Pinning them makes the explanation reproducible after edits. |
| How do you prevent duplicate approvals? | Check revision atomically, write approval and version in one transaction, and enforce a unique change-set reference. |
| Why not ask a model for the match score? | Explicit weights let users reproduce the calculation and see missing evidence. Models can propose language and relevance candidates that still need verification. |
| Why use an association table for skills? | One user has many skills and each skill can belong to many users. The association stores user-specific proficiency without duplicating the canonical skill. |
| When would you use a queue? | When work such as PDF extraction may outlast a request. Return a job ID, process with a lease, and make retries safe. |
| What is idempotency? | Retrying the same request should not produce a second effect. Bind the key to the owner, operation and payload. Reject a changed payload using that key. |
| What is RAG? | Retrieve authorized passages before generating an answer. It gives the model evidence to cite. It cannot guarantee factuality, so validate support and abstain when needed. |
| Why hybrid search? | Lexical search preserves exact terms like C++. Embeddings help with paraphrases. Combine ranks and compare against a lexical baseline on labeled examples. |
| Can a valid JWT be insufficient? | Yes. The session may have been revoked or the resource may belong to someone else. Check current access and ownership on each request. |
| What does a 503 tell the client? | The service is temporarily unavailable. A readiness response can distinguish database connectivity from an outdated schema without exposing private details. |

## Browser testing · Interview drill

**Can a component test pass while registration fails in a browser?** Yes. A mock can return 201 even if the real proxy rejects the Origin header. Trace the browser request through the Next.js route, then check the API status and database count. A second 409 tells us the API rejected the duplicate. A row count checks the persistent effect. See the [worked example](02-registration.md#step-6--read-the-browser-test-like-an-interview-problem).

## Whiteboard drills

1. **Five minutes** — Draw the [request and data flow](../ARCHITECTURE.md). Mark trust boundaries and show where a pasted job could attempt prompt injection.
2. **Ten minutes** — Model users, resumes, versions and applications. Show how to retrieve the exact resume used for an interview and what happens after deletion.
3. **Fifteen minutes** — Design a comparison engine. Discuss alias matching, missing inputs, overlapping employment and how to test score changes when evidence is added.

A strong answer names the user problem, explains the mechanism, gives a failure case and describes how to test it. After implementation, add a debugging story with the observed symptom, competing explanations, experiment, fix and regression test. Never substitute a hypothetical result for a real one.
