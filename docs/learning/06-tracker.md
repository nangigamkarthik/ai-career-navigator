# Phase 6.1 · Tracking an application

## 1. Try the workflow

Open **Account settings → Job matching → New job**. Paste this synthetic posting and confirm the requirements.

```text
Title: Data analyst
Company: Example Studio
Required: PostgreSQL
```

Choose **Application tracker**, select the confirmed job and click **Track job**. Expect **Saved** at revision 1. Choose **Mark Applied**, filter by Applied and search for Studio. Switch from Board to Table. Both show the same record because [React](../../apps/frontend/src/app/login/tracker.tsx) derives one visible list. See [choosing state structure](https://react.dev/learn/choosing-the-state-structure).

Refresh and reopen the tracker. Select the role and choose **Mark Interview**. Read the history from newest to oldest. Interview, Applied and Saved describe your recorded updates. The timestamps show when you recorded each change. No employer receives a submission.

## 2. Trace the write

1. The client sends `{"status":"interview","revision":2}` to `PATCH /api/v1/applications/{id}` through the [private proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts).
2. [FastAPI](../../apps/backend/app/matching/router.py) validates the request and enters the authenticated database transaction. The server derives ownership from the session.
3. [validate_change](../../apps/backend/app/tracker.py) checks the current status and revision. The transition table is a finite state machine. Saved can move to Applied or Withdrawn. Applied can move to Interview, Offer, Rejected or Withdrawn. Interview can move to Offer, Rejected or Withdrawn. Offer can move to Withdrawn or Rejected. Rejected and Withdrawn close the record.
4. An [UPDATE with RETURNING](https://www.postgresql.org/docs/current/sql-update.html) increments revision 2 only if it is still current. The service appends event 3 in the same [transaction](https://www.postgresql.org/docs/current/tutorial-transactions.html). A failure rolls back both operations.
5. [Migration 0014](../../apps/backend/migrations/versions/0014_tracker.py) gives each event a unique owner, application and revision. The latest event supplies the status. The list query joins the posting and events in one read. This avoids a query per card. Loading all histories works for the bounded job library. Revisit pagination if that bound grows.

## 3. Predict a race

Two tabs see Applied at revision 2. One selects Interview and the other selects Withdrawn. Predict the event count after both requests finish.

**Expected reasoning** — One update changes revision 2 to 3. The other gets HTTP 409 and reloads. There are three events including Saved. Checking the old value only in Python leaves time for another request to change it before the database write.

**Interview question** — Why use a unique key on job series? A new posting revision is still the same opportunity. A repeated save should reopen the original application without resetting progress. The record stays linked to the confirmed job version originally selected.

**Recall check** — Does Stop tracking delete the posting? No. Confirming it deletes the application and events. Deleting the parent job also removes its tracking history. Use synthetic data for this exercise.

[Transition matrix](../../apps/backend/tests/test_tracker.py) · [Concurrent API test](../../tests/integration/session_scenario.py) · [Browser test](../../apps/frontend/tests/browser/profile.e2e.mjs) · [Interview practice](INTERVIEW_PREP.md)
