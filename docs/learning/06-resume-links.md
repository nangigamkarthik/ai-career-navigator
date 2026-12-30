# Phase 6.3 · Which resume did I use?

## 1. Make two versions

Use the [synthetic posting](06-tracker.md). In Job matching, compare a reviewed profile with the confirmed posting. Review each suggestion, approve a version, then repeat with a different choice. See the [approval lesson](04-approval.md). Track that same posting.

Open **Application tracker**, select the application and click **Link resume**. Choose the first version you approved. Click **Preview selection** to verify its text, then **Save resume link**. Reload and open **Preview linked resume**. You should still see the earlier text even if a newer version exists. Select **Change resume** to replace it or **Unlink resume** to remove only the association. This records your own choice. The app cannot verify what you sent.

## 2. Follow the ID

1. The [React picker](../../apps/frontend/src/app/login/application-resume.tsx) requests choices only when opened. Each label includes the version number, approval time and a short ID. Two comparisons can both have a Version 1. Only the full UUID is used for writes.
2. The [FastAPI routes](../../apps/backend/app/matching/router.py) supply an authenticated database transaction. The [tracker service](../../apps/backend/app/tracker.py) joins approved versions to comparisons and requires the same owner and exact job revision. Titles can collide. Another revision of the same posting can have different requirements.
3. The selector receives metadata. Only previewing loads the full approved snapshot. The [tracker](../../apps/frontend/src/app/login/tracker.tsx) submits the version ID and current application revision. The server rechecks eligibility and uses a conditional update so stale writes fail with 409.
4. The list uses a LEFT JOIN. An unlinked application has no matching resume row and still appears. A link edit changes the revision without adding a status event. The tracker keeps only the current association.

## 3. Predict a deletion

Imagine an application at revision 8 with version A, two notes lines and three status events. A source review is removed and version A disappears. Which data survives?

[Migration 0016](../../apps/backend/migrations/versions/0016_resume_link.py) uses a [composite foreign key and selective SET NULL](https://www.postgresql.org/docs/18/ddl-constraints.html). The owner stays intact. Only the version ID clears. A [database trigger](https://www.postgresql.org/docs/18/sql-createtrigger.html) advances the revision to 9. Notes and all three status events remain. A stale tab still holding revision 8 must refresh. Deleting the job itself has different consequences because the tracker requires a job.

**Debugging exercise** — An application disappears when its resume is removed. First inspect the database row. If it exists, inspect the join type. If it is missing, inspect the foreign key deletion action.

**Interview question** — Why check eligibility on save when the dropdown already filters options? A client can submit another ID and a valid option can disappear between reading and saving. The server checks the relationship again, and the database enforces existence and ownership.

**Recall check** — Does unlinking delete the resume? No. It only clears the optional reference. Approving a new version never switches an existing link automatically.

[Validation tests](../../apps/backend/tests/test_resume_link.py) · [Database scenario](../../tests/integration/session_scenario.py) · [Browser scenario](../../apps/frontend/tests/browser/profile.e2e.mjs) · [Interview prep](INTERVIEW_PREP.md)
