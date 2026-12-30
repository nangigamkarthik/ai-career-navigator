# Phase 6.4 · Interview rounds and reminders

## Step 1 · Try two rounds

In **Account settings → Job matching → Application tracker**, select a tracked application. For a safe demo use the [sample posting](06-tracker.md).

1. Choose **Add round**. Enter Technical interview, choose Video, set a time tomorrow and add “Explain a SQL join”. Save it.
2. Add a phone screen for two hours from now. The upcoming list orders the two starts by time, even though the technical round was entered first. Click an upcoming interview to select its application.
3. Edit the phone screen. Change its time or set its status to Cancelled. The cancelled round moves to Interview history. Reopen it with Scheduled if a new date is agreed.
4. Reload and reopen the application. Check that the preparation notes survived and the application status did not change. Only choose Completed for a round that took place. Removing a round permanently deletes its notes.

## Step 2 · Trace one save

[React](../../apps/frontend/src/app/login/interviews.tsx) collects the name, mode, device-local time, status and optional notes. The browser's [local date and time field](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/datetime-local) has no offset. The client converts it to an instant before sending a PATCH. The [route](../../apps/backend/app/matching/router.py) accepts an explicit null round ID for creation or an existing ID for editing. The [service](../../apps/backend/app/rounds.py) requires a time zone and authenticates ownership through the scoped store.

One application has many rounds. [Migration 0017](../../apps/backend/migrations/versions/0017_rounds.py) uses a foreign key containing both owner and application IDs. A conditional update advances the parent revision before writing the child. If the round belongs to another application, the transaction rolls back the increment. A concurrent writer with an old revision must reload.

## Step 3 · Predict the SQL result

An application has three status changes and two interview rounds. How many rows would a direct join of both child tables produce? Six. Each event pairs with each interview. The [tracker query](../../apps/backend/app/tracker.py) instead uses two ordered [JSON aggregates](https://www.postgresql.org/docs/18/functions-aggregate.html), returning one application with three events and two rounds. The database index supports ordering a single application's rounds by start and ID.

## Step 4 · Test time and history

The [reminder function](../../apps/frontend/src/app/login/interview-time.ts) compares the start with the device clock. Upcoming rounds show a warning within 24 hours and another within one hour. The tracker checks roughly every 30 seconds while open. Times already passed require manual review. No background alerts, emails or calendar invites are sent. Confirm your device time zone before scheduling. Repeated local times during daylight saving changes use the browser's interpretation.

**Interview question** — Why separate round status from application status? A company can cancel one round while continuing the hiring process. A cancelled round is evidence of that schedule change only.

**Recall check** — What happens when an interview is rescheduled? Its ID stays the same, its start changes and the application revision advances. The tracker shows the current details per round, without a separate log of every edit.

[Input tests](../../apps/backend/tests/test_rounds.py) · [Reminder boundaries](../../apps/frontend/tests/interview-time.test.ts) · [Concurrent writes](../../tests/integration/session_scenario.py) · [Browser scenario](../../apps/frontend/tests/browser/profile.e2e.mjs) · [Interview prep](INTERVIEW_PREP.md)
