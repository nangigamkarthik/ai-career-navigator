# ADR 0001 · Local modular monolith with evidence-backed versions

**Accepted for Phase 0** · 2026-12-20

A single student needs to debug the complete product on one machine. Profile edits, comparisons and approvals must agree on ownership and source versions. A distributed transaction across independently deployed services would complicate both requirements.

**Decision** — Use a single Python application organized by business capability, a separate Next.js client and one PostgreSQL database. A worker may run the same application package in another process. Store private bytes behind a storage port. Persist confirmed snapshots and per-change decisions. Keep scores deterministic and language generation replaceable. Each authorized AI proposal carries evidence identifiers.

**Alternatives** — A browser-only app would struggle to isolate parsers and run reliable jobs. A Next.js-only backend would simplify deployment but split Python model integration from the main service. Microservices would require network failure handling and separate release coordination before there is evidence of scale. Hosted-only AI would break offline use and introduce disclosure risk.

**Consequences** — Module imports need review, migrations have one owner, and worker concurrency must be bounded. There is a common database failure domain. Isolate conversion immediately for safety. Consider independent services only after observing workload contention, different scaling or isolation needs and a stable interface. Record a superseding decision and obtain approval before changing the architecture.
