# Phase 6.2 · Application details and follow-ups

## 1. Try the feature

Open **Account settings → Job matching → Application tracker**. Select a tracked job or use the [synthetic posting](06-tracker.md). Open **Edit details** and enter a sample recruiter such as Sam at sam@example.com. Add an application date and a note about interview preparation. Set a follow-up a minute in the past and save.

Check the due count, then reload and reopen the application. The notes and time should survive. Click **Follow-ups due** to clear filters and put the earliest reminders first in the table. To dismiss one, clear its time and save. No email, background notification or recruiter contact occurs. A reminder remains until you change or clear it, even for a closed application.

## 2. Trace one save

- The [React editor](../../apps/frontend/src/app/login/application-details.tsx) holds unsaved changes separately. Blank values become JSON null. Save before leaving the record. Cancel discards edits.
- A browser [datetime-local input](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/datetime-local) contains local wall time. The editor converts it to an instant using the device time zone. For example, 09:30 at UTC+05:30 becomes 04:00 UTC. The application date stays a calendar day.
- The [FastAPI route](../../apps/backend/app/matching/router.py) accepts either a status transition or a complete details replacement. [Pydantic](https://docs.pydantic.dev/latest/api/standard_library_types/) rejects invalid dates, oversized text and follow-ups without a time zone. [Migration 0015](../../apps/backend/migrations/versions/0015_details.py) adds four nullable columns, so old applications start with empty fields.
- The [tracker service](../../apps/backend/app/tracker.py) updates only a matching owner, ID and revision. The [tracker screen](../../apps/frontend/src/app/login/tracker.tsx) compares the saved instant with the device clock every 30 seconds while mounted. Reload to fetch edits made elsewhere.

## 3. Debug a two-tab edit

Predict what happens when one tab edits notes at revision 2 while another records Interview. If Interview saves first, revision 3 blocks the old notes. Copy the draft before loading the latest details, reconcile and save again. The next revision can be 4 with only three status events. Revisions count accepted writes. History counts recorded status changes.

**Interview question** — Why avoid a database column named overdue? Time can pass without any database writes. A stored flag would drift unless a worker kept it current. Comparing a timestamp with the current clock avoids that extra process.

**Recall check** — A follow-up at 00:15 in UTC+05:30 falls on which UTC day? Subtract five hours and thirty minutes. It falls at 18:45 on the previous day. The application date must stay unchanged.

[Validation tests](../../apps/backend/tests/test_details.py) · [API checks](../../tests/integration/session_scenario.py) · [Browser test](../../apps/frontend/tests/browser/profile.e2e.mjs) · [Interview notes](INTERVIEW_PREP.md)
