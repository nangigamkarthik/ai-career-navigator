# 0021 · Bounded interview sessions and explainable feedback

Accepted for Phase 6.5 on 2026-12-30.

## Context

A student needs private practice on a specific job version, immediate feedback and reliable recovery after navigation or a lost response. There are at most four prompts with answers of at most 4,000 characters each.

## Decision

Create a new session on each explicit start. Store the job reference, rubric version and bounded question snapshot together. Keep answers and cue evidence in the snapshot. Compute the preparation plan from stored feedback. Serialize submissions and removal with a row lock. The question ID identifies a single submission slot. Require an explicit revision for removal.

English templates and regular expressions keep this step synchronous and free of model calls. Users can inspect the cue directly. A separate answer table could support independent edits and large analytic queries but would add joins and an ordering invariant. JSONB rewrites the small array on each answer. Revisit this choice if sessions grow or need per-answer reporting.

## Consequences

The history endpoint returns metadata only. Reopening a session loads its contents. Deleting the job or account cascades. Retry safety applies to answer submissions. Repeated session starts create separate attempts. Surface matches can misread negation and miss synonyms. Feedback cannot certify technical accuracy. Scheduling a real interview remains a separate tracker operation.
