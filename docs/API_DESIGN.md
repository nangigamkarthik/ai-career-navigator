# REST contracts · v1

The two Phase 1 probes and Phase 2 registration are implemented. All routes are relative to `/api/v1`. See [OpenAPI](../packages/api-contracts/openapi.json), [TypeScript definitions](../packages/api-contracts/schema.d.ts) and [probe examples](../packages/api-contracts/probes.json). The health proxy emits HTTP 502 with `{"status":"unreachable"}` on invalid upstream data, timeout or failed connection. Version breaking changes under a new prefix.

## Shared conventions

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

Only `POST /auth/register` is live in this section. It requires `Origin` matching the configured loopback web origin, JSON media type and `Content-Length` of at most 4096 bytes. The browser proxy also checks the host. The service admits 12 valid registration attempts per rolling minute per process. The account has no public read URL, so this endpoint omits a Location header. All registration responses use `no-store`.

I20a accepts JSON with exactly two fields. Use a plain email address with an ASCII local part, normalized domain and case-insensitive lookup. Preserve all password characters and require 15–128 Unicode code points. The [examples](../packages/api-contracts/registration.json) use synthetic data. A successful 201 returns only ID and normalized email. It creates no session. Duplicate requests get 409, invalid fields 422, malformed JSON 400 and an unavailable database 503. The public web route additionally validates origin and payload size. Registration is for local use only until the duplicate response is reviewed for account discovery risk.

| Method and path | Request | Success |
| --- | --- | --- |
| POST `/auth/register` public | `{email,password}` | 201 `Account{id,email}` |
| POST `/auth/login` public | `{email,password}` | 200 `Grant{access_token,expires_in:int,csrf_token}` and refresh cookie |
| GET `/auth/csrf` | Valid refresh cookie, same origin only | `{csrf_token}` for reload. No token rotation |
| POST `/auth/refresh` | Refresh cookie, trusted origin, CSRF header | 200 rotated cookie and Grant |
| POST `/auth/logout` | Same as refresh | 204 revoke family, clear cookie |
| GET `/me` | — | Account and `settings{theme,locale}` |
| PATCH `/me` | `{theme?,locale?,revision:int}` | Updated account settings |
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
| GET or DELETE `/documents/{id}` | — or confirmed deletion precondition | `Document{kind,state,sections:[{text,span,confidence?}],warnings:[string]}` or 202 cleanup |
| GET or POST `/resumes` | POST `{name}` | Page of Resume or 201 `Resume{name}` |
| GET or POST `/resumes/{id}/versions` | POST `{snapshot_id:id,document_id:id?,parent_id:id?,sections:[Section]}` | Page or 201 Version |
| GET `/resume-versions/{id}` | — | `Version{resume_id:id,number:int,snapshot_id:id,sections:[Section],warnings:[string]}` |
| GET or POST `/jobs` | POST `{text}` 1–50,000 characters, or approved `document_id` later | Page of Job or 202 analysis JobRef |
| GET `/jobs/{id}` | — | `Job{title,company?,number:int,requirements:[Requirement],confirmed:bool}` |
| POST `/jobs/{id}/revisions` | `{title,company?,requirements:[Requirement],confirm:bool}` | 201 new Job |
| POST `/matches` | `{version_id:id,job_id:id}` confirmed inputs | 201 Match, or 200 for existing comparison |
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
| GET or POST `/roadmaps` | POST `{path_id:id,snapshot_id:id}` | Page or 202 JobRef resolving to Roadmap |
| GET `/roadmaps/{id}` | — | `Roadmap{tasks:[{id,label,resource_url?,completed:bool}],estimated_hours:int?}` |
| PATCH `/roadmaps/{id}/tasks/{task_id}` | `{completed:bool,revision:int}` | Roadmap |
| GET or POST `/conversations` | POST `{title}` | Page or 201 Conversation |
| GET or POST `/conversations/{id}/messages` | POST `{body,source_ids:[id]}` up to 4,000 characters | Page of `Message{role,body,citations:[{document_id:id,span:[int,int]}]}` or 202 JobRef |
| POST `/interviews` | `{job_id:id,difficulty,category}` | 202 JobRef resolving to Session |
| GET `/interviews/{id}` | — | `Session{questions:[{id,category,question,feedback?}],plan:[string]}` |
| POST `/interviews/{id}/answers` | `{question_id:id,answer}` | 202 JobRef for rubric feedback |
| GET or POST `/applications` | GET `q?,status?,sort?` or POST Application fields | Page or 201 Application |
| GET, PATCH or DELETE `/applications/{id}` | Partial Application with revision or deletion precondition | Application with history or 204 |
| POST `/drafts` | `{job_id:id,snapshot_id:id,kind}` | 202 JobRef for `Draft{body,evidence:[id]}` |
| GET or PATCH `/drafts/{id}` | PATCH `{body,revision:int}` | Draft |
| GET `/analytics` | `from,to` dates, maximum 366 days | `{metrics:[{name,value:number?,sample_size:int,warning?}]}` |
| POST or DELETE `/consents/{provider}` | POST `{purpose,fields:[string]}` or revocation | 201 Consent or 204 |
| POST `/evaluations` evaluator only | `{dataset_digest,models:[string],config_version}` allowlisted | 202 JobRef |
| GET `/evaluations/{id}` evaluator only | — | `{dataset_digest,metrics:[{model,name,value:number?,cases:int}]}` |

Application input contains `{job_id:id,version_id:id?,applied_on?,status,recruiter?,notes?,follow_up_at?,interview_dates:[timestamp]}`. Resolve role and company from the linked job. Store status and interview events transactionally. Enforce allowed transitions. For every route test valid input, malformed and boundary values, access denial where applicable, dependency failures and schema drift before exposing a UI.
