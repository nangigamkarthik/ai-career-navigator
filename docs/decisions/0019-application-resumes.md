# 0019 · Link the approved snapshot used for a job

Accepted for Phase 6.3.

Store one optional resume version UUID on a tracked application. Keep the current selection only. A version number alone is ambiguous across comparisons. A new approval must never silently replace a previous choice. The user can preview the immutable version before linking. This does not establish that an application was submitted.

Expose only summaries of approved versions for the owner's pinned posting revision. Reuse the same eligibility predicate on writes. The composite foreign key enforces owner consistency. The service checks the comparison's job. This deliberately excludes unrelated postings, drafts and approvals for different job revisions.

Unlinking leaves the approved snapshot intact. Source deletion clears only version_id and advances the tracker revision through a trigger. Explicit updates already advance it. No resume content is duplicated in the tracker. Job deletion retains its existing cascade. See [the walkthrough](../learning/06-resume-links.md).
