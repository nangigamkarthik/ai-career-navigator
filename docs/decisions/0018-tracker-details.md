# 0018 · Private details and in-app reminders

Phase 6.2 adds four nullable columns to the existing owner-scoped application. Recruiter contact is plain text. Private notes stay outside retrieval and generation. Use a calendar date for the reported application day and a timestamp with time zone for the next reminder. The UI uses device local time and minute precision. It rejects nonexistent local times. Ambiguous times during clock changes use the browser's default interpretation.

Details and status share a revision to prevent lost updates. A details replacement requires all four fields and accepts null to clear each one. The status log still records only status changes. A reminder remains until cleared, rescheduled or deleted with the record. Calculate due state in the open tracker. This avoids a new worker or outbound messaging dependency. The UI does not run background alarms.
