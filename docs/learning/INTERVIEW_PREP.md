# Interview prep · Explain decisions with evidence

## Phase 6.5 · Mock interviews and safe retries

[Hands-on lab](06-practice.md) · [Domain logic](../../apps/backend/app/practice.py) · [Transaction](../../apps/backend/app/practice_store.py) · [Race test](../../tests/integration/session_scenario.py)

**How is the interview personalized?** A confirmed posting supplies required topics first. Templates use the selected question type and difficulty. Each question stores its focus and whether that came from a requirement or the job title. The same inputs produce repeatable prompts with fresh IDs.

**What is idempotency?** Repeating a request has the same effect as making it once. If a response is lost, submitting the same trimmed text for the same question returns the current session without another increment. Starting an interview intentionally creates a fresh attempt.

**Why use both a lock and a revision?** A row lock serializes writers during a transaction. A revision lets the service detect a stale delete after the user spent minutes reviewing a page. The answer endpoint checks the expected question ID under that lock. A different answer in a competing tab receives 409.

**Why store JSONB?** Questions, answers and feedback are read together, and the session has at most four questions. PostgreSQL keeps ownership and job references relational. Updating the array rewrites it. Separate rows would suit long sessions and question-level reporting.

**How would you evaluate the coach?** Build a consented or synthetic set of responses labeled by reviewers, including negations, paraphrases and plausible wrong answers. Measure precision and recall for each cue separately. A phrase match alone cannot judge factual accuracy. These measurements are proposed.

**Predict** — A four-question session shows revision 3. A delete arrives with revision 2. How many answers remain and what happens? Two answers remain. The server returns 409 and keeps the session. Reopen it to check what changed.

## Phase 6.4 · One-to-many relationships and scheduling

[Trace two rounds](06-interviews.md) and inspect the [query](../../apps/backend/app/tracker.py).

**Why use a separate rounds table?** Every round has its own time, mode, notes and state. A child table lets applications have different numbers of rounds without adding columns or rewriting a list.

**What causes duplicate rows in a join?** Joining three status events and two rounds through the same parent produces six combinations. Aggregate the events and rounds separately, each in its own order.

**What protects against a stale save?** The conditional application update only succeeds at the expected revision. It and the child write share one transaction. A mismatched child ID produces a rollback, keeping the original revision valid.

**How do you handle reminders across time zones?** Send an offset-aware instant, store it in PostgreSQL and convert to the device time zone for display. Compare instants for countdowns. A browser timer works for an open tracker. Alerts while offline would need a separate delivery mechanism.

**Debugging exercise** — An interview time passed but the round remains scheduled. This is intentional. A clock cannot establish attendance. The person records Completed, Cancelled or a new time.

## Phase 6.3 · Referencing approved resume versions

[Trace a saved link](06-resume-links.md) and read the [migration](../../apps/backend/migrations/versions/0016_resume_link.py).

**Why store an ID instead of the latest version number?** Numbering restarts for each comparison. A UUID pins the specific approved snapshot even after another approval. The tracker stores one current choice.

**What does the foreign key guarantee?** The pair of owner ID and version ID must identify a real approved version when linked. The service separately verifies that its comparison belongs to the exact tracked job revision. A dropdown alone cannot enforce that relationship.

**Why use a LEFT JOIN?** An application can exist before a resume is approved. An inner join would hide it. A left join preserves the application and returns empty resume fields.

**What happens to a stale tab after deletion?** The database clears the optional reference and a trigger advances the revision. A stale write fails with 409. The UI reloads the tracker so the user can check the updated state.

**Recall test** — What happens to status history after switching versions? It remains unchanged because the user edited an association without recording a new application stage.

## Phase 6.2 · Dates, reminders and partial updates

[Worked example](06-details.md) · [Validation tests](../../apps/backend/tests/test_details.py)

**Why two date types?** Application day is a calendar label. A follow-up is a moment that must compare correctly across time zones. Store the day as DATE and the reminder as TIMESTAMPTZ. Display the instant in the viewer's local zone.

**How do you distinguish clearing a value from leaving it alone?** A status request leaves details untouched. The details request includes all four fields and uses null for each cleared value. The API rejects an incomplete replacement.

**What prevents lost updates?** Both kinds of edit send a revision. The database checks it in the update statement. A stale request gets 409 and the user can review the latest saved data.

**Would reminders work when the browser is closed?** Due timestamps persist. The tracker displays them when opened. Reliable delivery outside the app would require separate scheduling and notification design.

**Debugging exercise** — If a note edit adds an Applied event, inspect the route dispatch. The details branch must advance the revision without invoking the status event writer.

## Phase 6.1 · Tracking applications

[Work through one example](06-tracker.md) and inspect the [36 transition cases](../../apps/backend/tests/test_tracker.py).

**Why use a state machine?** Checking that a status exists only validates its spelling. A state machine specifies which changes make sense from the current state. An offer is a valid status, but the tracker requires recording Applied before Offer.

**How do two tabs avoid losing changes?** The client supplies its last revision. A conditional SQL update checks that revision during the write. One writer advances it. The loser sees zero updated rows and receives 409. Refresh before retrying.

**What happens if the history insert fails?** The revision update rolls back in the same transaction. Separate commits could advance the revision without a matching event.

**How does the UI stay consistent?** React computes one filtered and sorted list and renders it two ways. Duplicating arrays for the board and table would require synchronizing every edit.

**Why use both owner checks and foreign keys?** The session decides which rows a person can access. Composite keys also prevent an application from referencing someone else's posting.

**Recall exercise** — Predict what happens to an Applied record when Track job is clicked again. The unique owner and job series key reopens the existing record. No extra Saved event is appended.

## Phase 5.5 · Defending a cited answer

[Trace the code](05-assistant.md) and [read the tests](../../apps/backend/tests/test_assistant.py). Practice each answer aloud, then change one assumption.

**How is this different from an LLM-based RAG pipeline?** Both retrieve authorized context. This assistant uses an explicit question grammar and fixed wording. Every supported claim has a known source type. It runs without inference but rejects unfamiliar phrasing.

**Why filter by owner before retrieval?** Ranking across accounts could leak private information or let unrelated rows crowd out relevant results. The session determines the owner, the query restricts rows and database policies enforce isolation. Test two users asking the same question.

**What makes a citation trustworthy?** Verify the record, revision, field and exact character slice. Then test whether it supports the actual claim. An employer mentioning Python cannot prove the applicant knows Python.

**How would you evaluate it?** Label answerable and unsupported questions separately. Measure correct answers among answerable cases, correct refusals among unsupported cases, exact quote matches and unauthorized disclosures. Always report denominators. Passing a small synthetic suite cannot predict accuracy on arbitrary questions.

**Debugging exercise** — A project disappears from answers after a description edit. Check its confirmation timestamp before changing retrieval thresholds. Editing can clear confirmation. Ask again after review.

## Phase 5.4 · Saved plans and concurrent edits

Start with the [worked example](05-roadmaps.md). Use the [integration assertions](../../tests/integration/session_scenario.py) to explain each guarantee.

**How do you handle a lost response after saving?** Retry the same path and review. A unique database key includes the authenticated owner. One request creates the plan with HTTP 201. A repeat returns the same plan with 200, keeping completed tasks.

**Why combine a lock with a revision?** The lock serializes writes while the transaction runs. The revision detects stale information the browser read before that transaction began. A stale update gets 409 and the client reloads. Holding a database lock while someone studies would waste connections.

**How do you prevent one user changing another user's task?** Derive the owner from the session, filter by owner, plan and task, and enforce database policies and composite foreign keys. A foreign plan returns 404. Guessing a UUID gives no access.

**How would you test this?** Send two saves concurrently and check for one ID. Send two updates at revision 1 and expect one success and one conflict. Reload in a browser, verify the saved checkbox and undo it. Repeat access with a second account.

**Quick calculation** — Completing the project first leaves 8 of 14 estimated hours. Why only 20% on the progress bar? The bar counts one of five tasks. Hours weight tasks differently. Neither measure certifies a skill.

## Phase 5.3 · Career path comparison

**How do you make a recommendation explainable?** The comparison reports a checklist, individual fact references, missing evidence and the denominator. Five equally weighted example skills make arithmetic easy to check. They cannot represent the requirements of every employer.

**Why can 0% and “Not assessed” mean different things?** A review containing only Excel has no overlap with the backend checklist. That is zero out of five. A review containing only projects has no skill evidence to assess. Returning null prevents the UI from presenting missing input as a score.

**Why use a dictionary?** Build an index from current confirmed fact IDs to catalog IDs. Resolve reviewed skills once. Each checklist entry then needs one average constant-time lookup. This avoids scanning every fact for every entry.

**Why keep embeddings separate?** A model can find a related or negated sentence. Only explicitly confirmed skill evidence earns coverage. The search and comparison features have different purposes.

**What happens if a review changes in another tab?** An old retained review conflicts with the latest one. Removed and inaccessible review IDs return 404. A skill whose confirmation was cleared requires a new review. [Walk through the exercise](05-career-paths.md).

## Phase 5.2 · Embeddings and hybrid retrieval

**Walk me through one query.** The API loads only records authorized for the live session. A local tokenizer and MiniLM model encode the query and passage windows. The code averages non-padding token vectors, normalizes them, ranks by cosine and optionally combines the results with keyword rankings. Every displayed suggestion points to a source excerpt.

**What is an embedding?** A learned vector describing an input. This model produces 384 coordinates per pooled passage. Similar directions can capture related phrasing without matching words. A vector cannot verify a claim.

**Why mask padding?** Batch inputs have equal lengths. Including padding would let the length of other examples distort the mean. Multiply by the attention mask and divide by the number of included tokens.

**Why normalize?** The dot product of unit vectors equals cosine similarity. Otherwise the vector magnitude also affects the score. Reject nonfinite, zero and incorrectly shaped vectors.

**Why fuse ranks?** Keyword span width and cosine are on different scales. Reciprocal rank fusion adds 1/(60 + position) per channel. Two second places beat one first place. The original literal excerpt is preferred on agreement.

**What was the trade-off?** The Windows synthetic run measured 95.71% hybrid Recall@5 versus 85.71% for keywords. Hybrid returned a suggestion for one of three unsupported queries. Keep keywords as default. Ten answerable cases cannot predict production quality.

**How did you handle privacy and failure?** Score only authorized rows. Use local verified model files. Keep embeddings request-local. Reuse keyword search when the runtime is unavailable, busy or over budget. [Study guide and exercises](05-semantic.md).

## Phase 5.1 · Private evidence search

**Explain the feature in 30 seconds.** The API derives the owner from the session and queries reviewed evidence. A Python keyword ranker handles catalog aliases and finds compact matches. Results carry the source ID, revision, field and character range. Each result is an excerpt for human review.

**Why filter before ranking?** Filtering after a global top five could let someone else's records crowd out all five of mine. SQL predicates and row policies keep those records out of the candidate set.

**What is a sliding window?** Keep a count for each requested token. Extend the right side until every term occurs, then shrink the left side while coverage holds. Each occurrence enters and leaves at most once. Ranking also requires sorting the matches.

**How do Recall@5 and MRR differ?** If four passages are relevant and ranks 2 and 4 are relevant, recall is 2/4 and reciprocal rank is 1/2. Move the first hit to rank 1 and recall stays the same while reciprocal rank becomes 1. Average across answerable queries. Report unsupported-query abstention separately.

**What did the experiment reveal?** Mean Recall@5 was 85.71% and MRR@5 was 0.90 on ten answerable synthetic queries. Three unsupported queries returned no hits. A negated sentence still matched Python, and a paraphrase failed. Exact offsets establish that a quote is faithful. They cannot establish that the quote answers the question.

**How would you evaluate embeddings?** Freeze passages and labels, test paraphrases and exact technical terms, compare rankings, and repeat cross-owner and deletion tests. Measure memory and latency separately. [Review the keyword baseline](05-search.md).

## Phase 4.2 · Approval and PDF

**What prevents two tabs from saving the same draft?** A revision detects an old view. A row lock makes concurrent operations wait. Once the first approval commits, the next sees the existing version and returns 409. A unique constraint on draft ID is the final safeguard. Different drafts use a shared series lock to allocate version numbers.

**Why send only the revision?** The API already owns the decisions. It rebuilds the expected suggestions from confirmed evidence and checks them before saving. Accepting arbitrary text here would let a client bypass review.

**How do retries work?** An export key identifies one request for an owner. Repeating it for that version returns the same job during its lifetime. Reusing it for a different version conflicts. A lease identifies a worker attempt. A late worker cannot overwrite a newer result.

**How would you test a PDF?** Extract and compare text order, test long words across pages, inspect a rendered page, and verify that URL-like text is inert. Then try a second account and delete the linked source. [Practice the full example](04-approval.md).

**Current project summary** — The application supports private extraction, job comparison, reviewable suggestions, immutable approvals and PDF downloads. Local rules work offline. The optional Ollama adapter was tested with a simulated HTTP connection. Describe your own contribution accurately, including where you used coding assistance.

## Phase 4.1 · Factual proposal review

**Practice a 30-second explanation.** “The server creates resume suggestions from selected, confirmed facts. A local model can optionally rank the skills. Its only allowed output is a list of indices. The server checks every index, preserves required priorities and falls back to rules on failure. Users can inspect the original, the proposal and its evidence, then save or reverse each decision.”

| Interview question | What to explain |
| --- | --- |
| Why restrict the output to indices? | The model cannot supply dates, employers, metrics or claims. The server renders saved wording. This limits creativity in exchange for predictable factual control. |
| Is schema validation sufficient? | No. An array of integers can still duplicate a skill or place a preferred item first. Check the entire permutation and each priority group. |
| How do you address prompt injection? | Keep raw documents and job instructions out of the prompt. Pass only trusted catalog names, priorities and integer positions. Give the model no tools. Validate returned data. |
| What if a model takes too long? | The worker has a ranking deadline and falls back to the deterministic order. A crashed worker loses its lease and another attempt can claim the job. |
| What prevents a stale decision? | The service locks the draft, verifies current evidence and compares the supplied revision with the saved revision. A stale write returns 409. |
| Does accepting a suggestion finalize the resume? | No. It records a reversible selection. The original profile and source file remain unchanged. |
| What did the tests establish? | Synthetic cases exercised invalid output, ranking, role isolation and review persistence. They do not measure live model accuracy, latency or a hiring outcome. |

**Debugging drill** — A model returns `{"order":[1,0],"summary":"Delivered 40% growth"}` for two confirmed skills. Should the app keep the order and ignore the extra field? The current gateway rejects the whole response. Pydantic forbids extra fields and the fallback keeps the original ordering.

**Recall** — Identify the three protections against duplicate requests, late workers and simultaneous edits. Explain the idempotency key, lease token and revision using [the walkthrough](04-tailoring.md), [adapter tests](../../apps/backend/tests/test_tailoring.py) and [database scenario](../../tests/integration/session_scenario.py).

**Real debugging example** — A skill was confirmed in review 1, reconfirmed alongside a project in review 2, then the project was deleted. The remaining review 1 still contained the same skill. Checking only its earlier revision caused a false 409. The current comparison checks the selected claim's identity, collection, values and confirmation. A changed claim still fails. This illustrates why choosing the right definition of equality matters.

## Phase 3.2 · Explainable job matching

**Practice answer** — “The application extracts candidate requirements from a posting. A person reviews each priority. The backend compares selected confirmed profile facts and optionally a reviewed resume with the confirmed job. It shows the denominator, evidence and reasons for excluded components. Synthetic tests reproduce the score and check account isolation.”

| Question | Answer to practice |
| --- | --- |
| Why avoid substring matching? | Java inside JavaScript is a false positive. Escaped aliases and token boundaries preserve distinct concepts. |
| Why use sets? | Repeating Python should not increase its weight. Process required skills first so a preferred duplicate adds no weight. |
| What is the difference between missing, unverified and omitted? | Missing means no supporting evidence in the review. Unverified means the upload alone mentions the skill. Omitted means confirmed support exists outside the selected evidence or the file lacks the term. |
| How do you avoid double-counting employment? | Sort relevant intervals by start date, merge overlaps and sum complete months. This costs O(n log n). |
| Why keep a null score? | There is no valid denominator. Zero means the system could assess at least one component but found no coverage. |
| How do concurrent comparisons behave? | Canonicalize the selected ID order, then use an owner-scoped unique key over input digest, date and policy. The losing insert reads the existing result. |
| Why is this a baseline? | Exact terms are reproducible and inspectable. They miss paraphrases and can misread negation. A labelled evaluation would be needed to measure accuracy. |

**Whiteboard exercise** — Explain why adding the confirmed SQL project doubles 38.46% to 76.92% while the weight stays 65. Then remove Docker from the posting. The result becomes 100% with only 50 weight assessed. Show the denominator alongside the score. See [the guided exercise](03-matching.md), [tests](../../apps/backend/tests/test_matching.py) and [scoring code](../../apps/backend/app/matching/score.py).

## Phase 3.1 · Resume intake and review

**Practice a 30-second answer.** “A signed-in user can submit a text PDF or DOCX. The API checks the upload and saves it with a job in PostgreSQL. A worker sends only file bytes to a networkless parser. The result includes source offsets and warnings. Users can correct the text while retaining the original. We tested simultaneous submissions, owner isolation and a stale worker with synthetic data.”

| Interview question | Reasoning to explain |
| --- | --- |
| Why is checking `.docx` insufficient? | The sender controls the name and MIME type. A ZIP signature alone also fits many formats. Validate package structure, relationships, expansion and XML before using paragraph text. |
| Why return 202? | The database has accepted a job. Parsing can still fail. Poll the private status endpoint for the outcome. Another user's job returns 404. |
| Why use PostgreSQL for this queue? | A single commit makes file and job visible together. Row locks coordinate claims. The trade-offs are polling, database storage and competition with other work. |
| Can a worker execute twice? | Yes. A worker may finish parsing after its lease expires. A second claim gets a new token. A conditional update prevents the first worker from publishing a late result. |
| Why are there three concurrency checks? | A client key identifies one submission. A lease identifies one processing attempt. A revision identifies the draft the human actually read. Each prevents a different race. |
| How does isolation help? | The parser has no database credentials or external network. The parent limits child resources and runtime. The worker validates returned JSON. These controls reduce impact without guaranteeing that every file is harmless. |
| What does `[7,21)` mean? | Fourteen Unicode code points in extracted text, starting at 7 and ending before 21. A correction stays separate so evidence positions remain meaningful. |
| How would you measure accuracy? | Label headings, expected text and order across representative authorized layouts. Evaluate missing sections, false splits and exact spans. Report scans separately. Passing synthetic tests cannot establish real-world accuracy. |

**Whiteboard drill** — Draw browser → proxy → API → PostgreSQL → worker → parser. The worker claims A, stalls, and a second worker claims B for the same job. The user then removes the resume. Predict the surviving result. Both completion updates affect zero rows because the record is gone. An upsert here could accidentally restore removed data.

**Quick recall** — What does the 5 MiB check miss? Why would 409 be correct after a successful first save? What should a textless PDF show? Look for decompressed size, stale revisions and the manual fallback in [the walkthrough](03-documents.md), [parser tests](../../apps/backend/tests/test_documents.py), [retry simulation](../../tests/integration/document_leases.sql) and [HTTP tests](../../tests/integration/session_scenario.py).

## Phase 2.6 · Career profile and skills

**Practice a 30-second answer.** “A signed-in user can record career facts and select which claims to confirm. The app maps skills to catalog IDs and keeps proposed projects out of qualifications. A profile revision prevents silent overwrites. A numbered snapshot preserves the exact facts the user reviewed. Tests exercise simultaneous saves, two-account isolation and deletion of linked evidence.”

| Interview question | What a good answer should cover |
| --- | --- |
| What is the difference between a skill and a user skill? | A catalog ID denotes one shared concept. A private claim joins that concept to one owner and an optional self-rating. The unique pair prevents a second JavaScript claim under “JS”. |
| Can the browser be trusted to enforce confirmation? | No. It disables proposed entries for clarity. The API independently checks membership, project status, duplicates and the expected revision in a transaction. |
| Why validate after merging PATCH fields? | An end date alone looks valid. It can still precede the saved start date. Validate the complete proposed state before writing. |
| What happens if two tabs both save revision 0? | Both try to create the first profile. The unique owner key lets one insert win. The other gets 409 and can load the latest state. |
| Why combine a revision number and a row lock? | A revision detects that a human edited an outdated copy. A lock prevents a second transaction from slipping in between checking that revision and saving the facts and snapshot. |
| Why does the database need transaction-local owner scope? | Connections are reused. Transaction-local settings end on commit or rollback. Forced row security checks both owner and live session. Queries also include the owner explicitly. |
| Why use JSONB here? | Collections have distinct fields but share provenance, review and revision logic. JSONB keeps the shapes flexible. Typed columns handle ownership and identity, and a generated skill ID enables a foreign key. Application validators must enforce the collection-specific rules. |
| Does confirmation prove a qualification? | It records the user's assertion and wording. It does not certify skill level, independently verify work, or turn ongoing work into completed work. |

**Whiteboard drill.** At revision 5 a user confirms two entries for the second time. They edit one of the entries and then remove it. What happens? Confirmation advances to revision 6 and creates review 2. Editing advances to 7, clears that entry's current confirmation and leaves the old snapshot intact. Removal advances to 8 and purges snapshots containing that source. Retained review numbers may have gaps.

**Recall check** — Name the constraint that stops duplicate claims, the HTTP response for an outdated revision, and the two places that reject a proposed project. Check your explanation against [the lab](02-profile.md), [validation tests](../../apps/backend/tests/test_profile.py), [two-user scenario](../../tests/integration/session_scenario.py) and [storage decision](../decisions/0007-career-profile.md).

## Phase 2.5 · Account deletion

**Practice a 30-second explanation.** “The server rechecks the user's password and the saved revision. One transaction disables the account, revokes every session and marks cleanup due. The browser receives 202 and clears its session. A worker removes the account and its dependent rows in a separate transaction. We paused that worker to verify immediate loss of access, then forced a cleanup failure and verified the retry.”

| Interview question | Answer to practice |
| --- | --- |
| Why return 202? | The durable request has committed. Removing the stored data is still pending. The user can close the tab. |
| Why verify the password when the JWT is valid? | Someone with an unattended session could otherwise request an irreversible action. The password check uses the signed-in owner's verified identity. A separate confirmation expresses intent. |
| What if another tab saved preferences? | A quoted `If-Match` revision is checked under locks. A mismatch returns 409 before the account state changes. The user must review the latest settings. |
| Does deleting a browser cookie sign out every device? | No. The database marks the account inactive for authentication and revokes every family. Each protected operation checks its live session, even when the JWT signature is valid. |
| Why avoid a session-linked job? | A revoked or expired session may disappear before cleanup runs. The deleting account itself carries a due time, so cleanup has an independent lifetime. |
| Why can a retry safely run after a crash? | The delete, foreign-key cascades and marker insert share one transaction. A crash before commit restores the pending work. After commit the row is gone, so another worker cannot select it. |
| Why change the lock during login? | Password verification can finish while deletion is starting. A second active-user check under a shared row lock orders the login against deletion. Either the new session gets revoked or creation fails. |
| What does deletion leave behind? | A time-limited opaque UUID and timestamp for future restore reconciliation. Local downloads are beyond server control. Backup restoration and external storage cleanup remain unverified. |

**Debugging exercise** — A request received 202, but an account row is still present. First check the state, revocation, worker availability, due time and retry count in the isolated test. A disabled row waiting for a retry is expected. An accepted new login would be a defect. Never log passwords, tokens or user content to diagnose it.

**Recall check** — Which transaction prevents access? Which removes data? How do you prove recovery? Explain it before reading [the lab](02-deletion.md), [the SQL failure injection](../../tests/integration/erasure.sql) and [the decision](../decisions/0006-account-erasure.md).

## Phase 2.4 · Private account exports

**Practice a 30-second answer.** “The browser submits a password and a request key. After verifying the signed-in owner, the API records one job in PostgreSQL and returns 202. A separate Python worker claims it, prepares a small JSON file and publishes it only while its lease is valid. Status and download both check the original session. We tested duplicate submissions, a late worker and a second account trying to read the file.”

| Interview question | Explain the mechanism | Evidence to show |
| --- | --- | --- |
| What does 202 guarantee here? | The job transaction committed. The file may still fail. Location identifies the status resource. | [API routes](../../apps/backend/app/exports/router.py) |
| What if two POSTs arrive together? | A unique constraint on owner, operation and key digest arbitrates duplicates. The same session gets the original job. The password proves identity each time and never becomes job input. | [Concurrent requests](../../tests/integration/session_scenario.py) |
| Is this exactly-once execution? | No. A crash can cause repeated attempts. The lease token and deadline permit only the current attempt to publish. The file and success state commit together. | [Claim and finish functions](../../apps/backend/migrations/versions/0006_exports.py) |
| Why use both a row lock and a lease? | The short lock arbitrates claims. The lease protects work after the transaction releases the lock. A new token rejects a late worker even if the replacement is still running. | [Rollback-only lease exercise](../../tests/integration/leases.sql) |
| What changes if the user saves preferences mid-export? | The worker checks the saved revision before publishing. A changed revision cancels the pending snapshot. A previously finished file stays a point-in-time copy. | [Settings example](02-export.md) |
| Why do two authenticated users get different answers for the same URL? | An ID identifies a resource. A live owner and the original session authorize access. A foreign session sees 404. An expired file returns 410 to its authorized requester. | [Service](../../apps/backend/app/exports/service.py) |
| Why keep files in PostgreSQL? | A single bounded JSON file fits an 8 KiB limit and a transaction. Large document exports would increase database and backup size. Revisit private object storage for those. | [Decision](../decisions/0005-account-exports.md) |

**Debugging follow-up.** Suppose the API returns 202 repeatedly, status stays queued and database readiness is green. Check whether the worker is polling successfully and whether the job is scheduled for later. Readiness checks the API and schema. It cannot establish that the worker is processing jobs. Repeating POST with a new key creates more work.

**Recall check.** Which value stays stable on a network retry? Which changes on a worker retry? Which value guards a preference edit? Answer from memory, then compare with the [walkthrough](02-export.md).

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
| Does creating a user prove who is using the app? | Registration creates a database record. Sign-in verifies a credential and creates a session. Email ownership requires a separate verification step that is still pending. |
| What protects two concurrent sign-ups? | Both clients can pass an application lookup. A unique email key and atomic insert guarantee at most one row. In the isolated test, one HTTP request got 201 and the other 409. |
| Can the database role promote a user? | The application can insert only ID, email key and password hash. PostgreSQL sets the default member role and the insert policy requires that role. The API has no update grant. |
| Why do the same passwords produce different hashes? | The library generates a fresh salt with every hash. Verification uses the stored algorithm settings and salt. |
| Why hash before starting the transaction? | Hashing is resource-intensive. Delaying connection checkout leaves the pool available for other requests. |
| What changes before opening registration to the internet? | Replace the revealing conflict response with a privacy-conscious verification flow, use HTTPS, tune a shared abuse-control policy and test it under load. |

**Practice** — Trace a 422 from the API to the form and explain why the form never displays a raw exception. Then describe how to prove the account is unchanged after a duplicate submission.

### Phase 2.2 · Login and session lifecycle

Read the [login lab](02-login.md) and [test record](../TESTING.md). Practice explaining the difference between a browser test with a fixture and a database integration test.

| Question | Interview answer |
| --- | --- |
| Why can two identical passwords produce different hashes? | Each password gets a random salt. Verification uses the salt and parameters in the saved encoding. A fresh hash normally differs. |
| Why do work when an account is missing? | Returning immediately can reveal account existence through response time. A dummy verification narrows this difference. A missing record always fails even if comparison succeeds. |
| How do you look up a credential before an owner is known? | A restricted database function accepts one normalized email and returns the active credential for that address. The application has no direct SELECT privilege on users. |
| Is a semaphore a rate limiter? | It bounds simultaneous work. The sliding window limits starts over time. Two hash slots alone could still admit many requests per minute. |
| Can a valid password immediately grant a session? | The account may have been disabled during verification. Recheck account eligibility in the session transaction. Future resource requests also need authorization. |
| What did the Playwright failure teach you? | The router and password field both announced alerts. Scoping to the form selected the intended feedback without relying on DOM order. |

### Session interview follow-ups

| Question | Interview answer |
| --- | --- |
| What survives a reload? | The HttpOnly refresh cookie. The page bootstraps a session-bound CSRF value and obtains a new short-lived access token. |
| Why keep an absolute deadline? | Sliding the deadline forward on every refresh could keep a stolen session alive indefinitely. |
| Why check the owner twice? | The signed subject and session ID must match the same active database row. A revoked family must fail even while a JWT has time left. |
| Why are both a browser lock and a database lock useful? | Browser coordination prevents normal tabs from accidentally racing. PostgreSQL mediates clients that can bypass browser coordination. |
| Why raise an error after leaving the transaction? | Raising inside the transaction rolls back the revocation. Detect replay, commit the security change, then return 401. |
| How did the contract drift check help? | Python versions described HTTP 413 and 422 differently. Comparing the generated schemas isolated the wording. Explicit descriptions made the contract stable across versions. |

### Phase 2.3 · Editing settings

| Question | Answer and follow-up |
| --- | --- |
| Why PATCH? | A region-only change can leave the theme untouched. The API requires a revision and at least one supported field. |
| Can two authenticated requests still conflict? | Yes. The first update increments the revision. Another write using the old revision affects zero rows and gets 409. |
| What does a transaction guarantee here? | The initial row creation, conditional update and return of saved values share one transaction. A failed update rolls back the first insert too. |
| Where does the owner ID come from? | The verified token subject. PostgreSQL checks that the active session belongs to that subject. The request body cannot choose an owner. |
| What does a preview prove? | It shows the React draft. Reloading and checking the API response verifies persistence. A second account is needed to check isolation. |

**Practice** — Draw the [two-tab example](02-settings.md) from memory. Explain why automatically retrying with a fresh revision could overwrite a change the user never saw.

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
