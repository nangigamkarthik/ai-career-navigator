# 0020 · Schedule private rounds per application

Accepted for Phase 6.4.

Each interview round belongs to one application. Store its latest time, name, mode, preparation notes and state. Keep completed and cancelled rounds visible as history until removed. Do not infer completion or change an application stage from the clock.

Reuse the parent revision and authenticated transaction. This may reject unrelated concurrent edits but prevents a stale deletion or duplicate submission from silently winning. The tracker reads rounds and events in independent ordered aggregates. Round notes stay private and outside the retrieval corpus.

Compute reminders while the tracker is open, using the device clock and the saved instant. No background jobs or external calendar integration. This is separate from future mock interview sessions and feedback.
