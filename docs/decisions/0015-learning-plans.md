# 0015 · Save learning plans per reviewed path

Accepted for Phase 5.4.

A learner needs to resume practice after a reload without silently changing an earlier checklist. Save the rubric, ordered tasks, estimates and project guide in a single synchronous transaction. The bounded calculation uses the existing checklist. A background worker would add polling and retry state without a long-running operation.

A unique owner, review and path key makes duplicate saves safe. Foreign keys carry the owner and cascade deletion from the source review. Forced row-level security requires a live session. Progress is private and self-reported. It cannot become evidence for matching.

Lock the plan row before checking its revision and changing a task. This can reject simultaneous edits to different tasks. The client reloads on conflict so the learner can decide whether to retry. Derive counts and remaining hours from task timestamps. A new review can have a separate plan. No automatic carryover, external model or paid service is required.
