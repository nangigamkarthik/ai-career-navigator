# Threat model and release checklist

Design targets only. Protect credentials, contact details, resumes, application history, private embeddings, model context, logs and backups. Threat actors include anonymous clients, another signed-in member, a malicious document author, a compromised dependency and a misconfigured operator. The browser, uploads, model outputs and remote services are untrusted. Trust transitions occur at the same-origin proxy, API authentication, database transaction, storage adapter, worker sandbox and provider gateway.

## Abuse cases and controls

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
