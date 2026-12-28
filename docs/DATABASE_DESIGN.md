# PostgreSQL data design

The baseline and [0002_users](../apps/backend/migrations/versions/0002_users.py) are implemented. The remaining tables are designs. The API role has column-specific insert privileges on `id`, `email_key` and `password_hash` only. Forced row-level security permits new active members. There is no user read or update policy yet. Login must introduce a separate, narrowly scoped credential lookup. Downgrading this revision would remove accounts, so never run it against stored user data without explicit approval.

## Relationships

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : opens
    SESSIONS ||--o{ REFRESH_TOKENS : rotates
    USERS ||--o| PROFILES : maintains
    PROFILES ||--o{ USER_SKILLS : claims
    SKILLS ||--o{ USER_SKILLS : identifies
    PROFILES ||--o{ EDUCATION : includes
    PROFILES ||--o{ EXPERIENCES : includes
    PROFILES ||--o{ PROJECTS : includes
    PROFILES ||--o{ CERTIFICATIONS : includes
    USERS ||--o{ DOCUMENTS : owns
    USERS ||--o{ RESUMES : organizes
    RESUMES ||--o{ RESUME_VERSIONS : contains
    DOCUMENTS o|--o{ RESUME_VERSIONS : supplies
    USERS ||--o{ JOB_DESCRIPTIONS : saves
    JOB_DESCRIPTIONS ||--o{ JOB_REQUIREMENTS : specifies
    RESUME_VERSIONS ||--o{ MATCH_ANALYSES : compared
    JOB_DESCRIPTIONS ||--o{ MATCH_ANALYSES : targeted
    MATCH_ANALYSES ||--o{ SKILL_GAPS : explains
    MATCH_ANALYSES ||--o{ CHANGE_SETS : motivates
    CHANGE_SETS ||--o{ PROPOSALS : groups
    CHANGE_SETS o|--o| RESUME_VERSIONS : produces
```

```mermaid
erDiagram
    USERS ||--o{ LEARNING_ROADMAPS : follows
    CAREER_PATHS ||--o{ LEARNING_ROADMAPS : guides
    LEARNING_ROADMAPS ||--o{ LEARNING_TASKS : includes
    USERS ||--o{ JOB_APPLICATIONS : tracks
    JOB_DESCRIPTIONS ||--o{ JOB_APPLICATIONS : targets
    RESUME_VERSIONS o|--o{ JOB_APPLICATIONS : used
    JOB_APPLICATIONS ||--o{ APPLICATION_EVENTS : records
    JOB_DESCRIPTIONS ||--o{ INTERVIEW_SESSIONS : prepares
    INTERVIEW_SESSIONS ||--o{ INTERVIEW_QUESTIONS : includes
    USERS ||--o{ CONVERSATIONS : starts
    CONVERSATIONS ||--o{ MESSAGES : contains
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : splits
    DOCUMENT_CHUNKS ||--o{ EMBEDDINGS : encodes
    MESSAGES ||--o{ CITATIONS : cites
    DOCUMENT_CHUNKS ||--o{ CITATIONS : supports
    USERS ||--o{ BACKGROUND_JOBS : requests
    USERS ||--o{ AI_USAGE_LOGS : incurs
    EVALUATION_RUNS ||--o{ AI_EVALUATION_RESULTS : measures
```

## Reading the dictionary

Every table has `id uuid PK` and `created_at timestamptz NOT NULL`. Fields are required unless marked `?`. `ref(table)` means a UUID foreign key indexed for joins. `U(...)` means unique, `I(...)` means B-tree index. `enum` means checked text. All timestamps use `timestamptz` shortened to `ts`. Mutable user records include `revision int > 0` and `updated_at ts`. Validate JSONB against versioned schemas. Use JSONB for frozen evidence and outputs, keep editable relationships normalized.

Except `users` itself and rows marked catalog or lab, add `owner_id uuid REFERENCES users(id)`, `UNIQUE(owner_id,id)` and an owner-leading index for list queries on `(owner_id,created_at DESC,id DESC)` where used. References between private tables use `(owner_id, foreign_id)` to prevent linking two accounts. Index child foreign keys with owner first. Check permissions in services and enforce transaction-local owner policies in PostgreSQL. Missing scope denies access. Use narrow identity lookup functions for pre-authentication. Catalog writes require curator role. Lab rows hold synthetic data only and require evaluator access.

### Identity and confirmed profile · Phase 2

| Table | Columns and access paths |
| --- | --- |
| users | email_key text U, password_hash text, role enum(member,curator,evaluator), state enum(active,deleting,disabled). Normalize email for lookup. Self access by id |
| account_settings | owner_id U, theme enum(system,light,dark), locale text |
| sessions | expires_at ts, revoked_at ts?, csrf_nonce bytea, I(owner_id,expires_at) |
| refresh_tokens | session_id ref(sessions), digest bytea U, used_at ts?, expires_at ts, partial U(session_id) where unused |
| profiles | owner_id U, display_name text, summary text, locale text |
| skills · catalog | canonical_name text U, category enum(technical,soft) |
| skill_aliases · catalog | normalized_name text U, skill_id ref(skills) |
| user_skills | profile_id ref(profiles), skill_id ref(skills), level smallint? 1–5, U(profile_id,skill_id) |
| education | profile_id ref(profiles), institution text, qualification text, start_date date?, end_date date? |
| experiences | profile_id ref(profiles), employer text, title text, kind enum(job,internship), start_date date, end_date date?, description text, I(profile_id,start_date) |
| projects | profile_id ref(profiles), name text, status enum(completed,ongoing,proposed), description text, url text?, I(profile_id,status) |
| certifications | profile_id ref(profiles), issuer text, name text, awarded date?, expires date? |
| achievements | profile_id ref(profiles), description text, occurred_on date? |
| preferences | profile_id ref(profiles), kind enum(role,location,interest), value text, U(profile_id,kind,value) |
| profile_snapshots | profile_id ref(profiles), number int, facts jsonb, U(profile_id,number) |

Reject reversed known dates. Profile facts other than preferences carry `confirmed_at ts?`. Clear confirmation on edits. On explicit confirmation capture only reviewed facts with stable fact IDs, source references and statuses. An old snapshot remains auditable until deletion.

### Content, scoring and approvals · Phases 3–4

| Table | Columns and access paths |
| --- | --- |
| documents | kind enum(resume,job,profile,resource,roadmap,application,export), object_key text? U, sha256 bytea, size_bytes bigint >= 0, state enum(quarantined,ready,failed,removed), source_revision int, I(owner_id,sha256) |
| resumes | name text, I(owner_id,updated_at) |
| resume_versions | resume_id ref(resumes), number int > 0, parent_id ref(resume_versions)?, snapshot_id ref(profile_snapshots), document_id ref(documents)?, change_set_id ref(change_sets)? U, content jsonb, template text, U(resume_id,number) |
| job_descriptions | series_id uuid, number int, title text, company text?, raw_text text, document_id ref(documents)?, confirmed_at ts?, U(owner_id,series_id,number) |
| job_requirements | job_id ref(job_descriptions), category enum(skill,experience,education,eligibility,responsibility,keyword,technology), priority enum(required,preferred,unknown), skill_id ref(skills)?, text text, source_span int4range, I(job_id,priority) |
| match_analyses | version_id ref(resume_versions), job_id ref(job_descriptions), policy text, score numeric(5,2)? 0–100, breakdown jsonb, U(version_id,job_id,policy) |
| skill_gaps | match_id ref(match_analyses), requirement_id ref(job_requirements), kind enum(omitted,unverified,missing), U(match_id,requirement_id) |
| change_sets | match_id ref(match_analyses), state enum(review,approved,discarded), prompt_version text, I(owner_id,state) |
| proposals | set_id ref(change_sets), path text, original text, proposed text, evidence jsonb, decision enum(pending,accept,reject), U(set_id,path) |

A manual resume can have no document. Save corrections as new versions. Job revisions are new rows with their own requirements. Enforce same-resume parentage and same-job gap membership. Add the optional change-set FK after both sides exist in Phase 4. In Phase 2 create only the job records needed for account operations. Check every cited fact against the pinned snapshot before saving. Snapshot and match rows are immutable, except explicit erasure.

### Planning, retrieval and applications · Phases 5–6

| Table | Columns and access paths |
| --- | --- |
| career_paths · catalog | slug text U, title text, rubric_version text |
| path_skills · catalog | path_id ref(career_paths), skill_id ref(skills), weight numeric > 0, U(path_id,skill_id) |
| learning_resources · catalog | url text U, label text, checked_at ts, category text |
| learning_roadmaps | path_id ref(career_paths), snapshot_id ref(profile_snapshots), estimate_hours int? >= 0, I(owner_id,path_id) |
| learning_tasks | roadmap_id ref(learning_roadmaps), position int, label text, resource_id ref(learning_resources)?, completed_at ts?, U(roadmap_id,position) |
| job_applications | job_id ref(job_descriptions), version_id ref(resume_versions)?, applied_on date?, status enum(saved,applied,interview,offer,rejected,withdrawn), recruiter text?, notes text?, follow_up_at ts?, I(owner_id,status,applied_on), I(owner_id,follow_up_at) |
| application_events | application_id ref(job_applications), kind text, occurred_at ts, details text?, I(application_id,occurred_at) |
| outreach_drafts | job_id ref(job_descriptions), snapshot_id ref(profile_snapshots), kind text, body text, evidence jsonb |
| interview_sessions | job_id ref(job_descriptions), difficulty enum(easy,medium,hard), plan jsonb, ended_at ts? |
| interview_questions | session_id ref(interview_sessions), position int, category text, question text, answer text?, feedback jsonb?, U(session_id,position) |
| conversations | title text, I(owner_id,updated_at) |
| messages | conversation_id ref(conversations), position int, role enum(user,assistant), body text, U(conversation_id,position) |
| document_chunks | document_id ref(documents), ordinal int, section text, body text, search tsvector, U(document_id,ordinal), GIN(search) |
| embeddings | chunk_id ref(document_chunks), model_revision text, value vector(384), U(chunk_id,model_revision) |
| citations | message_id ref(messages), chunk_id ref(document_chunks), span int4range, U(message_id,chunk_id,span) |

Use typed link tables for derived search documents, one per source type (snapshot, version, job, roadmap, resource or application), each with `document_id ref(documents) U` and the respective source FK. Require exactly one origin for each derived document. Recheck visibility on reads. The initial vector width is a design assumption. Confirm it against the selected model before migration. Separate incompatible dimensions and reindex before switching.

### Operations · Phases 2–7

| Table | Columns and access paths |
| --- | --- |
| background_jobs | kind text, idempotency_key text, request_digest bytea, inputs jsonb, status enum(queued,running,succeeded,failed,cancelled), attempts int >= 0, run_after ts, lease_until ts?, lease_token uuid?, result_ref uuid?, error_code text?, U(owner_id,kind,idempotency_key), partial I(run_after,id) for queued jobs, I(lease_until) for running |
| provider_consents | provider text, purpose text, fields jsonb, granted_at ts, revoked_at ts?, I(owner_id,provider,purpose) |
| ai_usage_logs | job_id ref(background_jobs)?, provider text, model text, input_tokens int?, output_tokens int?, latency_ms int >= 0, cost_usd numeric(12,6)?, outcome text, I(owner_id,created_at) |
| evaluation_runs · lab | dataset_digest text, config jsonb, code_revision text, I(dataset_digest,created_at) |
| ai_evaluation_results · lab | run_id ref(evaluation_runs), case_key text, model text, metrics jsonb, U(run_id,case_key,model) |

Job inputs contain IDs and revisions only. Validate polymorphic result references by job type and owner. Expiry queries use a timestamp index if plans justify it. Start with exact vector search in the owner's subset. Check `EXPLAIN ANALYZE` on synthetic volumes before adding indexes. Writes pay for every index. No sharding or partitioning planned.

## Proposed retention policy

| Data | Normal lifetime and removal |
| --- | --- |
| Account, profile, saved sources, versions, plans, applications, interviews, drafts and chats | Until user deletion. Show affected dependencies before deleting a source. Purge linked snapshots, versions, derived text, vectors, citations and affected generated answers. Detach optional application links while retaining independent tracking fields |
| Files, indexes, exports | Keep authorized originals until source deletion. Remove failed quarantine and temporary exports within 24 hours. Derived search data follows source lifetime |
| Sessions and refresh history | Keep consumed digests until family expiry for replay detection. Purge expired families within 24 hours |
| Finished jobs, consent and usage | Keep jobs 7 days, metadata-only usage 30 days, consent until revoked or account deletion. Retain pending erasure jobs until cleanup succeeds |
| Catalog and synthetic evaluation rows | Retain versioned references until superseded and unused. Retain reproducible evaluation records for the associated release |

Account deletion immediately disables access and queues cleanup. Purge live rows and objects within a proposed 24 hours, including logs linked to that account. Retry partial deletion and alert on delay. Keep encrypted backups at most 30 days and replay deletion records before restoring access. Keep only opaque erasure IDs until backup expiry. These are product targets subject to deployment review.
