# Threat model and release checklist

Phase 6.5 stores private practice responses with the confirmed job version. Owner filters, a composite foreign key and forced row policies restrict session access. The worker has no read grant. History excludes answer bodies. Answers stay out of URLs, account JSON v1 and model calls. A submitted answer remains until its session, source job or account is deleted. The UI renders text without HTML interpretation. Avoid including personal details in practice answers.

Interview round writes scope both the application and the round by authenticated owner. Forced row policies require an active session. Removing a tracked application removes its rounds. Preparation notes are excluded from retrieval, generated documents and account JSON v1. The agenda sends no messages.

Application resume choices and writes check the current owner and pinned job ID. The preview endpoint checks the session again. Foreign applications and ineligible versions return 404. The tracker stores a reference only. Linking never submits a resume.

Recruiter contact and notes follow the application's owner policies. They are excluded from search, model input and account JSON v1. No notification or contact is sent. Deleting the application removes its details.

Tracking uses the authenticated owner and forced row-level security on applications and events. A foreign application returns 404. Only a current revision can change or remove tracking. Job deletion removes associated tracking. The UI asks for confirmation. No external requests or employer messages are triggered by status changes.

The assistant accepts only a question. It derives scope from the session, reads the authorized corpus on each request and treats source content as display text. No conversation is stored. The UI clears prior answers on edit. Ask again to reflect changes in another tab.

Learning plans use session-scoped reads and writes plus forced row-level security. The server supplies task text and project links. Only following a guide opens an external site, without a referrer. Removing the source review cascades to the plan and its tasks. Completion does not change profile facts.

Career comparison derives the owner from the live session. It rejects foreign reviews, superseded reviews and unconfirmed or changed skill evidence. The browser cannot submit scores, weights or arbitrary skill lists. No model or outside service receives the comparison.

Phase 5.2 restricts embeddings to the same owner-filtered passages. Model installation fetches only pinned public files. The API verifies hashes and loads local bytes without remote model code or user-selected paths. It never sends private text to a model provider. The process caches the public runtime. Vectors and scores are transient. A nonblocking process lock, batch limit and soft time budget bound work. A native call can outlast the soft budget.

Phase 5.1 search accepts only keywords and a source category in a private POST body. The owner comes from the live session. Owner predicates and existing forced row policies apply before ranking. No new cache, model or search history. Display excerpts as literal text. Rerun authorization and check revisions before using a passage in any future generated answer. A citation can be stale after a concurrent change.

Phase 4.2 revalidates confirmed evidence on approval and restricts PDF generation to owned versions. No HTML, URL fetches or custom template code. The isolated renderer uses the parser limits. The API limits each owner to five new PDF jobs per minute, enforces a 512 KiB result cap and serves private attachments with no-store and nosniff. Expired rows become unreadable before worker cleanup. Warn users that downloaded files survive source deletion.

Phase 4.1 treats a job or upload as untrusted text. A model cannot return sentences, tool calls or evidence IDs. The gateway accepts only a valid permutation preserving priority. The local service must be trusted and offline. A model name alone cannot establish where inference runs. Ranking is disabled by default and additionally requires user opt-in. The API permits up to five pending or recently created requests per owner in a rolling minute. Generation logs exclude prompts and private data. [Regression tests](../apps/backend/tests/test_tailoring.py) use synthetic examples.

Phase 3.2 limits postings to 50,000 characters, 50 saved series per owner and 100 reviewed terms per revision. Both HTTP boundaries cap JSON at 400,000 bytes. The API checks exact source offsets and canonical skill identity, resolves facts from the owner's retained review and computes scores server-side. No arbitrary URLs or model calls. Account export v1 excludes postings and scores. Deleting a job removes all its revisions and comparisons.

Phase 3.1 implements [bounded local intake](decisions/0008-document-intake.md). The proxy and API check file size and framing separately. The parser limits PDF pages to 25 and DOCX input to 250 members, 16 MiB expanded and 200 times compression per part. It rejects disallowed paths, macros, external relationships, encrypted inputs and nested ZIPs. Parsed text is capped at 60,000 code points and 60 sections. The worker accepts at most 512 KiB of validated output. The networkless container runs as UID 10001 with dropped capabilities and a read-only root. Each child has a 256 MiB address space, four soft CPU seconds, five hard CPU seconds and seven seconds of wall time.

Failed jobs clear content. Overdue quarantine is swept by a running worker after 24 hours. Successful originals remain private until deletion. Database backups can retain prior data. No public file route, OCR, antivirus guarantee, remote analysis or production security certification. Use synthetic files locally. See [verification](TESTING.md).

Design targets only. Protect credentials, contact details, resumes, application history, private embeddings, model context, logs and backups. Threat actors include anonymous clients, another signed-in member, a malicious document author, a compromised dependency and a misconfigured operator. The browser, uploads, model outputs and remote services are untrusted. Trust transitions occur at the same-origin proxy, API authentication, database transaction, storage adapter, worker sandbox and provider gateway.

## Abuse cases and controls

### P21 · Career profile

Derive the owner from the verified bearer and lock the live session for the transaction. Every private table forces [row-level security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) and requires both transaction-local owner and live session. Use explicit owner predicates too. Editor searches filter the local catalog. Private text stays in request bodies and is rendered as text. The API rejects credential-bearing project URLs and disallows non-HTTP schemes. Project URLs are never fetched. No third-party processing occurs. Source removal deletes referencing snapshots and account erasure cascades through all profile tables. The account v1 download remains limited to identity and settings.

### I20e · Account deletion

Require the current password, exact boolean confirmation, trusted origin, bearer and quoted latest settings revision. The request has no owner parameter. Every session is revoked before success. Browser tab notifications clear the UI, while database checks enforce access independently. Only the worker may call the parameterless cleanup operation. Tests pause the worker, reject a second device and simulate failure during marker insertion. A generic warning reports retries, and a running worker checks the 24-hour target each minute. See [remaining backup and monitoring limits](decisions/0006-account-erasure.md).

### I20d · Account export

The API checks the member's password on each submission and checks the active owner and original session on status and download. The worker receives a fixed selection of account fields via its own database role. Neither job rows nor logs should hold the password, bearer or cookie. [Migration 0006](../apps/backend/migrations/versions/0006_exports.py) uses [restricted definer functions](https://www.postgresql.org/docs/18/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY). The proxy rebuilds the result path and response fields. The attachment has a constant filename, `no-store` and `nosniff`. Expiry blocks new reads even if the worker is offline. Protect local database volumes, backups and downloaded copies separately. Physical removal of expired data depends on worker availability.

### I20c · Preferences

GET and PATCH require a bearer grant. PATCH additionally requires a trusted origin and bounded JSON. The browser proxy forwards no refresh cookie on this path. PostgreSQL checks session ownership and active state before saving. The API rejects client-supplied owners and stale revisions. [The disposable test](../tests/integration/session_scenario.py) checks a forged owner field, account isolation, a revoked session and concurrent saves.

### I20b · Local sign-in and sessions

The service shares the registration attempt budget and hash slots. The [lookup decision](decisions/0002-login-lookup.md) restricts pre-authentication reads. Missing, disabled and deleting accounts take the dummy verification path. Failures share a generic 401. These controls reduce obvious timing differences without guaranteeing equal response times. Registration still reveals duplicate addresses. See [implemented session controls](decisions/0003-sessions.md) and [test limits](TESTING.md). Keep this build local and use synthetic accounts.

### I20a · Implemented local registration controls

- Accept same-origin loopback JSON POSTs with a declared body length of at most 4096 bytes. Reject unrecognized fields. Neither proxy forwards browser cookies nor does registration issue a session. Validation errors include only allowlisted field names.
- Use argon2-cffi with Argon2id, 64 MiB, three passes and one lane, plus library-generated salts. Two simultaneous hash slots and a sliding limit of 12 admitted attempts per minute bound work for this single-process local setup. Rate state resets on restart and is shared by all local users.
- Database privileges and forced insertion policy restrict account creation to ordinary members. The API role cannot read the users table. The one-statement conflict path avoids unique violation details in logs.
- A 409 reveals whether an address is taken. Do not enable public registration until email verification, account discovery protection, distributed throttling, HTTPS and retention controls are reviewed. Synthetic accounts only during development. Registration does not verify ownership of an inbox.

| Priority and failure | Required control | Verification |
| --- | --- | --- |
| Critical · Another user reads a resume, job, download or vector | Resolve actor server-side. Use owner predicates, composite FKs and forced row policies. Set transaction-local owner on a non-owner runtime role without BYPASSRLS. Separate migration role. Scope storage and job outputs too | Two accounts swap IDs across every object type, pooled connections and search. Return no data or existence hint |
| Critical · Stolen credentials or replay | Argon2id with at least 19 MiB, two iterations and parallelism one, then benchmark. Generic login failures, account and IP throttling. Short signed JWTs with pinned algorithm, issuer, audience, expiry, subject and active session check | Expiry, revocation, replay and concurrent refresh tests |
| High · Cross-site requests or script injection | Same origin by default. Explicit trusted origins only, no credentialed wildcard. Trusted Origin check on browser mutations. CSRF header on cookie mutations. Escape text, disable raw HTML, restrict links and enforce CSP | Cross-site form, forged origin and unsafe preview tests |
| Critical · Hostile PDF, DOCX or template | Enforce 5 MiB at proxy and application, extension, signature and content checks. Reject macros, encrypted archives, nested archives, external relationships, traversal and excessive decompression. Random private names | Boundary files, corrupt archives, oversized decoded content and parser timeouts |
| Critical · Converter reads host or fetches remote content | Unprivileged ephemeral sandbox, read-only root, isolated temp storage, no secrets, host socket, network or arbitrary paths. Cap CPU, memory, processes, time, pages and output. Fixed templates only, escape inserted values. Disable LaTeX shell escape | Verify denied egress and local reads, termination and cleanup. Disable conversion if isolation is absent |
| High · Prompt injection or invented achievements | Treat documents and chat as data. No model tools. Scope sources before retrieval, validate citations, claim details and output shape. Require review | Embedded instructions, fabricated metrics and irrelevant-source cases |
| High · Private data leaves device | Explicit provider, purpose and field disclosure. Default deny. Recheck consent at dispatch. Minimize fields. Keep local path functional | Revoke while queued and assert no external call |
| High · SQL injection, abusive filters or denial of service | Parameterized queries and allowlisted sorting. Bound text, queue depth, pagination, timeouts and per-user concurrency. Limit login, upload and generation individually | Invalid sort, oversized body, rate limit and pool exhaustion cases |
| High · Secrets, logs, backups or dependency compromise | Inject secrets at runtime, pin reviewed packages and images, scan dependencies, encrypt backups, private volumes, log only allowlisted fields. Do not sync private volumes into source folders | Secret scan, synthetic log audit, restore drill and erasure replay |
| High · Partial failure, duplicate job or stale approval | Transactions, version checks, leases, idempotency and retry caps. Commit revocation even on failed refresh. Fail closed if auth or validation fails | Crash before completion, duplicate key, stale revision and database outage |
| Medium · Misconfiguration or silent failure | Restrict network exposure and privileged docs, sanitized probes, bounded metrics and alerts. Keep audit actions pseudonymous | Inspect exposed ports and errors, simulate failed deletion and stalled queue |

### Session lifecycle

Use 10-minute access JWTs held in memory, a high-entropy opaque refresh cookie with a 14-day absolute family limit, `HttpOnly`, `SameSite=Strict`, no Domain and `Secure` over HTTPS. Permit explicit loopback-only development settings. Store only token digests. Rotate under a row lock. Reuse revokes the family. Coordinate simultaneous tab refreshes and require login again after ambiguous replay. Provide a same-origin CSRF bootstrap bound to the session, validate it on refresh and logout, and never put tokens in URLs. Reauthenticate for account export and deletion. No curator or evaluator privilege grants access to another member's private data.

Derive the CSRF token with a dedicated server-side signing key and the session ID and nonce. This lets the same-origin bootstrap return a stable token after reload without storing the raw token. Compare using a constant-time function.

## Release checklist

- [ ] Verify owner isolation, role denials and connection scope reset. Check worker lease access through a narrow claim operation.
- [ ] Review HTTPS, cookie flags, CORS, CSRF, CSP, input bounds, access expiration, key rotation and rate limits.
- [ ] Test untrusted uploads and isolated conversion before enabling those routes.
- [ ] Review evidence, consent, safe rendering, prompt manipulation and model failure behavior.
- [ ] Scan repository, containers and dependency locks. Document remediation and block unresolved critical findings.
- [ ] Exercise backups, restoration, account export and [deletion deadlines](DATABASE_DESIGN.md). Test logs and alerts for leaks.
- [ ] Practice incident handling. Disable affected routes, revoke sessions or keys, preserve sanitized evidence, assess impact and verify remediation before re-enabling.

This checklist covers access control, configuration, supply chain, cryptography, injection, design, authentication, integrity, monitoring and error handling using the [OWASP Top 10](https://owasp.org/Top10/2025/). Implementation references include [password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [CSRF defenses](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), [file uploads](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [prompt injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html), [refresh rotation guidance](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14) and [PostgreSQL row security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html).
