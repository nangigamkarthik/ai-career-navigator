# REST contracts · v1

Phase 6.5 implements the interview routes below synchronously. Start with `category` set to mixed, technical, behavioral, hr or project and `difficulty` set to easy, medium or hard. A new attempt requires the latest confirmed job version. Summaries exclude the question array and plan. Detail includes source, focus, prompts, stored answers and cue feedback. Progress is `revision - 1`. Only the next question accepts new text. Retries compare trimmed text. Missing records return 404, conflicts 409 and invalid bodies 422.

Phase 6.4 adds ordered `rounds` to application responses. Authenticated `PATCH /applications/{id}` accepts `revision` plus `round_id` (null creates, UUID edits), `title`, `mode` (video, phone, in_person), `starts_at` (ISO timestamp with offset), nullable `notes` and `state` (scheduled, completed, cancelled). To delete a round send `revision` and `remove_round_id`. All return the updated application. Stale edits return 409, invalid input 422 and inaccessible records 404. Interview practice sessions remain separate.

Phase 6.3 adds `GET /applications/{id}/versions` for approved version summaries scoped to the tracked posting revision. `PATCH /applications/{id}` accepts a third body shape with `revision` and required nullable `version_id`. Null detaches. Responses include nullable `resume_version` with ID, comparison ID, version number and creation timestamp. Invalid or foreign associations return 404, stale writes 409. Fetch preview text through the existing private version endpoint.

Phase 6.2 extends `PATCH /applications/{id}`. Send either the existing status change or a details replacement containing `revision` and all four nullable fields `recruiter` (240 characters), `notes` (4000), `applied_on` (ISO date) and `follow_up_at` (ISO timestamp with offset). Null clears a field. Detail edits advance the revision without appending a status event. Responses include these fields. Stale edits return 409.

Phase 6.1 implements authenticated `GET /applications` returning the owner's tracked jobs and ordered events, `POST /applications` with `job_id` for a confirmed current posting (201, replay 200), and `GET /applications/{id}`. PATCH takes `status` and positive integer `revision`. DELETE requires a quoted revision in `If-Match` and returns 204. A stale revision or disallowed transition returns 409. Missing and foreign IDs return 404. Each record includes allowed next states. Filters and sorting run on the bounded job library in the client. Additional input fields in the roadmap below remain planned.

Phase 5.5 adds authenticated `POST /assistant` with `{"question":"Is PostgreSQL a confirmed skill?"}` (1–160 trimmed characters). Return 200 with `answer`, `citations` using search offsets, `insufficient` and `suggestion`. Unsupported questions and missing evidence have no citations. Invalid bodies return 422 and missing credentials return 401. Single-turn only. Conversation storage remains planned.

Phase 5.4 implements authenticated `GET /roadmaps` for summaries, `POST /roadmaps` with `path_id` and `snapshot_id` for creation (201 with Location, 200 on replay), `GET /roadmaps/{id}` for detail and `PATCH /roadmaps/{id}/tasks/{task_id}` with a boolean `completed` and positive integer `revision`. PATCH returns the full plan. Reload on 409. Foreign resources return 404 and invalid inputs return 422. See [ADR 0015](decisions/0015-learning-plans.md).

The health probes, registration, login, CSRF bootstrap, refresh, logout, preferences, account export, job status, download, account deletion, career profile, skill catalog and manual confirmation are implemented. All routes are relative to `/api/v1`. See [OpenAPI](../packages/api-contracts/openapi.json), [TypeScript definitions](../packages/api-contracts/schema.d.ts) and [probe examples](../packages/api-contracts/probes.json). The health proxy emits HTTP 502 with `{"status":"unreachable"}` on invalid upstream data, timeout or failed connection. Version breaking changes under a new prefix.

## Shared conventions

### Phase 5.3 · Career comparison

Authenticated GET `/career-recommendations` returns the nine starter paths, latest retained review ID and number if available. POST `{snapshot_id,path_ids}` on the same route with two distinct path slugs. Return rubric version, review number and ordered comparisons containing estimated coverage, skill rows with fact references, gaps and a practice project. Missing or foreign review returns 404. Superseded or edited evidence returns 409. Unknown or duplicate paths return 422.

### Phase 5.2 · Retrieval modes

POST `/search` also accepts `mode` of `keyword` (default), `semantic` or `hybrid`. Return the effective mode, optional model revision, fallback reason and cited excerpts. All modes share the same authorized corpus. Related passages are suggestions only.

### Phase 5.1 · Private evidence search

POST `/search` with bearer and JSON `{query,source}`. Query is 1–160 trimmed characters. Source defaults to `all` or selects `profile`, `resume` or `job`. Return 200 with `mode`, `results` and `insufficient`. Up to five excerpts include source ID, revision, label, field path and zero-based half-open Unicode offsets. No owner override, raw query in the URL, generated answer or stored search history.

Mode `lexical-v1` returns a maximum of 320 characters per hit. Job positions refer to the posting text. Resume positions refer to the saved section text. Fact positions refer to the named field or the resolved canonical skill name. The record revision is the job or resume version number or the profile fact revision. An empty list sets `insufficient` to true. Invalid input returns 422, and a missing or revoked session returns 401.

### Phase 4.2 · Approval, versions and PDF

POST `/tailorings/{id}/approve` with `{revision}`. Return 201 once per draft, 409 for pending, stale, empty or already approved. GET `/matches/{id}/versions` for approved versions newest first. GET `/resume-versions/{id}` for a single saved version with display name, comparison, draft, number, creation time and ordered sections with evidence IDs.

POST `/resume-versions/{id}/exports` with Idempotency-Key and `{format:"pdf",template:"classic"}` for a 202 JobRef. Poll `/background-jobs/{id}` then GET `/resume-exports/{id}` with bearer. Missing, foreign or expired PDF jobs return 404. Only successful jobs serve bytes. The 15-minute lifetime starts at submission. These routes supersede future resume collection proposals below.

### Phase 4.1 · Tailoring

POST `/tailorings` with bearer, origin, `Idempotency-Key` and `{match_id,template:"classic",mode:"rules"|"local"}`. Local requests explicitly opt into ranking with catalog skill names and priorities only. Return 202 and a private JobRef with Location. Poll `/background-jobs/{id}`. Success resolves to `/tailorings/{id}`. GET `/matches/{id}/tailoring` resumes the latest job for a comparison. Same owner and key reuse the job, conflicting input returns 409.

GET the change set for cited original and proposed text, effective mode, fallback reason and revision. PATCH `/tailorings/{id}/changes/{change_id}` with `{decision,revision}`. Decisions are reversible during review. Stale revisions or superseded inputs return 409. Foreign objects return 404. Final approval belongs to V41.

### Phase 3.2 · Job review and comparison

POST `/jobs` with `{text}` (1–50,000 characters) to synchronously create a private 201 draft with suggested title, company and source-linked requirements. GET `/jobs` returns the latest revision per series, recent match summaries and the latest retained profile review with selectable evidence. GET `/jobs/{id}` retrieves an immutable revision. POST `/jobs/{id}/revisions` with title, optional company, requirements and explicit confirmation to create the next revision. A superseded base returns 409. DELETE the latest `/jobs/{id}` with its quoted number in `If-Match` to remove the series and comparisons.

POST `/matches` with confirmed `job_id`, `snapshot_id`, selected `fact_ids` and optionally both `document_id` and `document_revision`. Until the resume version editor exists, the server pins this selection as comparison input. With an upload, credit requires supporting selected evidence and matching reviewed text. GET `/matches/{id}` returns the preserved explanation. The same inputs, policy and UTC day reuse the saved result (200, otherwise 201). All reads require a live owner session. Foreign inputs return 404. Invalid source spans or extra fields return 422. JSON transport is bounded at 400,000 bytes.

### Phase 3.1 resume intake · implemented locally

POST `/documents` with bearer, origin, `Idempotency-Key` and exactly two multipart parts, `kind=resume` and `file` (PDF or DOCX, 1 byte to 5 MiB plus at most 16 KiB framing). Return 202 with Location pointing to `/api/v1/background-jobs/{id}`. A document and its single parse job share a UUID. Same owner and key with different bytes returns 409. Reuse is valid until deletion. Document jobs have null `expires_at`. A successful job points to `/api/v1/documents/{id}`. Failed jobs expose only `invalid_document` or `parser_unavailable`.

GET `/documents` lists up to ten retained uploads for the active owner. GET `/documents/{id}` adds ordered sections with heading, source text, zero-based half-open Unicode span and optional correction, plus warnings. PATCH with JSON `{revision, corrections}` replaces the draft array in source order, using null to retain an original. DELETE with quoted `If-Match` revision removes the row synchronously and returns 204. Foreign or absent objects return 404. Stale revisions return 409. Drafts never confirm profile claims.

### Phase 2.6 career profile

Use the authenticated session for all calls. GET `/profile` starts at revision 0 with empty basics and facts. PUT saves basics and preferences. A fact has `id`, `collection`, a typed `data` object, last changed `revision`, `source` set to manual, `confirmed_at` and `created_at`. The profile also returns the latest retained snapshot number. First save basics before adding facts.

Use the current aggregate revision on every mutation. POST a fact's fields to `/profile/{collection}` with a quoted `If-Match` revision. PATCH sends `revision` and changed fields. DELETE uses `If-Match` and an empty body. POST `/profile/confirm` with selected IDs and revision creates an immutable numbered snapshot of those facts. Exclude proposed projects from confirmation. A stale write returns 409, a foreign or absent fact returns 404 and invalid fields return 422. Each successful mutation increments the profile revision once. Reads of skills and fact collections support `limit` and `cursor`. The editor uses the complete profile and local catalog filtering. Profile JSON inputs are bounded at 64 KiB.

### Phase 2.5 deletion contract

Send `DELETE /me` with the current bearer, trusted origin, `If-Match` containing the quoted positive revision from `GET /me` and JSON `{"password":"<current password>","confirm":true}`. The owner comes only from the session. Return 422 for invalid confirmation or precondition syntax, 409 for a stale revision, 401 for invalid credentials or session, and 429 for the shared credential budget. Only a committed request returns 202 `{"status":"deleting"}` and expires the refresh cookie. All sessions lose access immediately. No job link or subsequent authentication is required. A lost response can leave the outcome unknown. Never automatically replay the request.

### Phase 2.4 export contract

POST `/me/export` with bearer, origin, a fresh printable `Idempotency-Key` and only `{password}`. Verify the password on every submission. A retry from the same session with that key gets the same job ID and current state for seven days, even if preferences subsequently change. A different session reusing that owner's key gets 409. The operation is fixed to account export v1. Credentials are proof and never part of the stored request.

The 202 Location points to `/api/v1/background-jobs/{id}`. Poll with the same session's bearer. Queued or running jobs suggest a one-second wait. Success links to `/api/v1/downloads/{id}` for one hour from submission. Both reads return 401 for an invalid session and 404 outside the requesting owner and session. A premature download returns 409. Expired downloads return 410. Failed or cancelled jobs return a safe error code. Use a fresh key and password for a new snapshot.

The attachment `career-navigator-account.json` contains `schema_version` 1, `exported_at`, `account` (ID, normalized email, role and creation time) and `settings` (saved theme, locale and revision). Exclude login secrets, session and job internals. Unsaved edits stay in the browser.

### Session and settings conventions

The [Phase 2.2 examples](../packages/api-contracts/login.json) use placeholders. Send the grant as `Authorization: Bearer <access_token>` for `/me`. Browser POST, PUT, PATCH and DELETE require the trusted loopback origin. Refresh and logout require `X-CSRF-Token` and the `navigator_refresh` cookie scoped to `/api/v1/auth`. The proxy checks same-origin fetch metadata on GET and forwards only the expected credential. Error and success responses use `no-store`.

The [settings examples](../packages/api-contracts/preferences.json) start at revision 1 with `system` and `en`. Send a positive integer revision and at least one of theme (`system`, `light`, `dark`) or locale (`en`, `en-IN`, `en-GB`, `en-US`). An omitted field stays unchanged. Null values and unknown fields return 422. An expired or revoked session returns 401. Read the latest GET before resolving a 409.

- JSON, snake_case, UUID identifiers, UTC RFC 3339 timestamps and ISO dates. Below, `id` denotes a UUID, `?` an optional or nullable field, brackets an array and `Page<T>` an object with `items:T[]` and `next_cursor:string?`. Named fields without a type default to text. Resource responses include `id`, `created_at` and, for mutable records, `revision:int`. Reject unknown fields and client-supplied owners, roles and computed scores.
- Require bearer access and ownership unless public or explicitly cookie-authenticated. Derive owner from the validated session. Foreign IDs return 404. Require current revision on mutable writes, including deletes via `If-Match`. An edit to immutable content creates a new version. Return 409 on stale input or conflicting idempotency key.
- Collection GETs support `limit` 1–100 (default 25) and opaque cursor bound to owner, filters and ordering. Default order by creation time and ID descending. Use allowlisted sort columns. Mutations never use GET. Use `Cache-Control: no-store` on private and health responses.
- Use 200 for reads and updates, 201 with `Location` for creates, 202 with `Location` and `JobRef` for queued work, 204 without body for deletion or logout unless shown. Async POSTs require `Idempotency-Key` of 16–128 printable characters. Same owner, operation, key and request digest return the same job during retention. Reauthorize before returning results.
- Map invalid JSON to 400, invalid credentials to 401, role or CSRF failures to 403, missing to 404, conflict to 409, size to 413, media type to 415, field errors to 422, throttling to 429 with `Retry-After` and dependency outage to 503. Mask unexpected errors with 500. One error shape except readiness.

```json
{"error":{"code":"invalid_dates","message":"End date precedes start date.","fields":[{"path":"end_date","code":"range"}],"request_id":"req_demo"}}
```

## Phase 1 · public probes

| Method and path | Input | Response |
| --- | --- | --- |
| GET `/health/live` | None | 200 `{"status":"ok"}` when the HTTP process can respond. No database call |
| GET `/health/ready` | None | 200 `{"status":"ready","checks":{"database":"ok","schema":"ok"}}` only on successful query and schema at head |
| GET `/health/ready` degraded | None | 503 with the same keys. Status `not_ready`, database `ok` or `error`, schema `ok`, `error` or `skipped`. Skip schema on DB failure |

Total readiness budget two seconds including pool wait. A stale or absent migration yields database ok and schema error. Never include a connection string, host, SQL, stack trace or version. Browser distinguishes unreachable API from a 503. A UI retry makes a fresh request.

```json
{"status":"not_ready","checks":{"database":"error","schema":"skipped"}}
```

## Phase 2 · identity and career facts

Registration, login, export and deletion require `Origin` matching the configured loopback web origin, JSON media type and `Content-Length` of at most 4096 bytes. The browser proxy also checks the host. These credential checks share 12 attempts per rolling minute per process. The account has no public read URL, so registration omits a Location header. All registration responses use `no-store`.

I20a accepts JSON with exactly two fields. Use a plain email address with an ASCII local part, normalized domain and case-insensitive lookup. Preserve all password characters and require 15–128 Unicode code points. The [examples](../packages/api-contracts/registration.json) use synthetic data. A successful 201 returns only ID and normalized email. It creates no session. Duplicate requests get 409, invalid fields 422, malformed JSON 400 and an unavailable database 503. The public web route additionally validates origin and payload size. Registration is for local use only until the duplicate response is reviewed for account discovery risk.

| Method and path | Request | Success |
| --- | --- | --- |
| POST `/auth/register` public | `{email,password}` | 201 `Account{id,email}` |
| POST `/auth/login` public | `{email,password}` | 200 `Grant{access_token,expires_in:int,csrf_token}` and refresh cookie |
| GET `/auth/csrf` | Valid refresh cookie, same origin only | `{csrf_token}` for reload. No token rotation |
| POST `/auth/refresh` | Refresh cookie, trusted origin, CSRF header | 200 rotated cookie and Grant |
| POST `/auth/logout` | Same as refresh | 204 revoke family, clear cookie |
| GET `/me` | Bearer token | `{id,email,revision,settings:{theme,locale}}` |
| PATCH `/me` | Bearer, trusted origin, JSON `{theme?,locale?,revision:int}` | Same shape as GET, revision advanced. Stale writes return 409 `stale_settings` |
| POST `/me/export` | `{password}` recent authentication | 202 JobRef for private archive |
| DELETE `/me` | `{password,confirm:true}` recent authentication | 202 `{status:"deleting"}` and clear cookie. No subsequent session required |
| GET or PUT `/profile` | PUT `{display_name,summary,roles:[string],interests:[string],locations:[string],revision:int}` | Profile with fact lists and revision. First save uses revision 0 |
| GET `/skills` | `q?` up to 80 characters | Page of `{id,canonical_name,category}` |
| GET or POST `/profile/{collection}` | POST Fact by collection | Page of Fact or 201 Fact |
| PATCH or DELETE `/profile/{collection}/{id}` | Changed fields and revision or deletion precondition | Updated unconfirmed Fact or 204 |
| POST `/profile/confirm` | `{revision:int,fact_ids:[id]}` | 201 `Snapshot{id,number:int,facts:[Fact]}` |

Allowed collections and Fact inputs follow [the dictionary](DATABASE_DESIGN.md). Skills use `{skill_id:id,level:int?}`, projects `{name,status,description,url?}`, education `{institution,qualification,start_date?,end_date?}`, experiences `{employer,title,kind,start_date,end_date?,description}`, certifications `{name,issuer,awarded?,expires?}` and achievements `{description,occurred_on?}`. All fact edits also advance profile revision. Reject future completed work, inverted dates and invalid statuses. Names 1–160 characters, descriptions up to 4,000. Validate email and bound passwords to 15–128 characters without truncation. Never return hash or raw tokens beyond the intended grant.

The job status and download endpoints in the next table are introduced in Phase 2 for account exports. Export jobs receive only account and session references after password verification. Deletion jobs must continue after session revocation using narrowly scoped cleanup permissions.

## Phases 3–4 · compare and tailor

| Method and path | Request | Success |
| --- | --- | --- |
| POST `/documents` | Multipart `file` and `kind`, PDF or DOCX up to 5 MiB. Resume first, job later | 202 JobRef resolving to Document |
| GET, PATCH or DELETE `/documents/{id}` | Read, correct or remove a private resume | Document or 204 |
| GET or POST `/resumes` | POST `{name}` | Page of Resume or 201 `Resume{name}` |
| GET or POST `/resumes/{id}/versions` | POST `{snapshot_id:id,document_id:id?,parent_id:id?,sections:[Section]}` | Page or 201 Version |
| GET `/resume-versions/{id}` | — | `Version{resume_id:id,number:int,snapshot_id:id,sections:[Section],warnings:[string]}` |
| GET or POST `/jobs` | POST `{text}` 1–50,000 characters | Workspace or 201 Job |
| GET `/jobs/{id}` | — | `Job{title,company?,number:int,requirements:[Requirement],confirmed:bool}` |
| POST `/jobs/{id}/revisions` | `{title,company?,requirements:[Requirement],confirm:bool}` | 201 new Job |
| POST `/matches` | Confirmed job and selected evidence as above | 201 Match, or 200 for existing comparison |
| GET `/matches/{id}` | — | Match including evidence and scoring policy |
| POST `/tailorings` | `{match_id:id,template,mode}` | 202 JobRef resolving to ChangeSet |
| GET `/tailorings/{id}` | — | `ChangeSet{revision:int,state,changes:[Change]}` |
| PATCH `/tailorings/{id}/changes/{change_id}` | `{decision:accept or reject,revision:int}` | Updated ChangeSet |
| POST `/tailorings/{id}/approve` | `{revision:int}` | 201 Version or 409 pending decisions or stale facts |
| POST `/resume-versions/{id}/exports` | `{format,template,pages:int}` PDF initially | 202 JobRef for approved content |
| GET `/background-jobs/{id}` | — | `JobRef{id,status,result_url?,error_code?,retry_after_seconds:int?}` |
| GET `/downloads/{id}` | Authenticated owner before expiry | 200 attachment with safe filename, or 410 on expiry |

`Section{heading,items:[{text,fact_ids:[id]}]}` requires verified support for claims. `Requirement{category,priority,text,skill_id:id?,span:[int,int]}` uses zero-based half-open Unicode offsets into the source. `Change{id,path,original,proposed,fact_ids:[id],decision}`. Matches contain nullable overall and skills scores, components, weights, evidence references, missing terms, skill gaps, relevant project IDs, warnings, improvements, policy and estimate label. See [worked calculation](AI_ARCHITECTURE.md). JobRef returns only relative allowlisted result paths and never raw storage keys.

## Phases 5–7 · expansion contracts

| Method and path | Request | Success |
| --- | --- | --- |
| POST `/career-recommendations` | `{snapshot_id:id,path_ids:[id]}` | 200 `{paths:[{path_id:id,estimate:number?,evidence:[id],gaps:[string]}]}` |
| GET or POST `/roadmaps` | POST `{path_id:slug,snapshot_id:id}` | Owner summaries or synchronous 201 Roadmap, 200 on existing plan. One plan per path and review |
| GET `/roadmaps/{id}` | — | `Roadmap{tasks:[{id,label,resource_url?,completed:bool}],estimated_hours:int?}` |
| PATCH `/roadmaps/{id}/tasks/{task_id}` | `{completed:bool,revision:int}` | Updated Roadmap or 409 on revision conflict. A missing or foreign task returns 404 |
| GET or POST `/conversations` | POST `{title}` | Page or 201 Conversation |
| GET or POST `/conversations/{id}/messages` | POST `{body,source_ids:[id]}` up to 4,000 characters | Page of `Message{role,body,citations:[{document_id:id,span:[int,int]}]}` or 202 JobRef |
| GET or POST `/interviews` | POST `{job_id:id,difficulty,category}` | Owner history or 201 practice session for a confirmed current job |
| GET or DELETE `/interviews/{id}` | DELETE requires a quoted revision in If-Match | Practice session with questions, feedback and plan or 204 |
| POST `/interviews/{id}/answers` | `{question_id:id,answer}`, 1–4000 characters | 200 updated session, identical retry returns current session. Conflicting or out-of-order answers return 409 |
| GET or POST `/applications` | GET `q?,status?,sort?` or POST Application fields | Page or 201 Application |
| GET, PATCH or DELETE `/applications/{id}` | Partial Application with revision or deletion precondition | Application with history or 204 |
| POST `/drafts` | `{job_id:id,snapshot_id:id,kind}` | 202 JobRef for `Draft{body,evidence:[id]}` |
| GET or PATCH `/drafts/{id}` | PATCH `{body,revision:int}` | Draft |
| GET `/analytics` | `from,to` dates, maximum 366 days | `{metrics:[{name,value:number?,sample_size:int,warning?}]}` |
| POST or DELETE `/consents/{provider}` | POST `{purpose,fields:[string]}` or revocation | 201 Consent or 204 |
| POST `/evaluations` evaluator only | `{dataset_digest,models:[string],config_version}` allowlisted | 202 JobRef |
| GET `/evaluations/{id}` evaluator only | — | `{dataset_digest,metrics:[{model,name,value:number?,cases:int}]}` |

Application input contains `{job_id:id,version_id:id?,applied_on?,status,recruiter?,notes?,follow_up_at?,interview_dates:[timestamp]}`. Resolve role and company from the linked job. Store status and interview events transactionally. Enforce allowed transitions. For every route test valid input, malformed and boundary values, access denial where applicable, dependency failures and schema drift before exposing a UI.
