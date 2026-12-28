# Phase 4.2 · From review to an approved resume

**Practice goal** — Explain what should happen if two tabs try to approve the same draft, or the user edits a project tomorrow.

## Try the journey

1. Follow [the comparison exercise](03-matching.md) and [the suggestion exercise](04-tailoring.md) using a synthetic display name, PostgreSQL and an ongoing project. Select both facts. Choose the rules path.
2. Accept the skills summary and reject the project rewrite. The project description should stay verbatim. Check that the heading still says ongoing. A rejected summary has no original text and disappears. With only a rejected summary, the resume would be empty and approval stays disabled.
3. Select **Approve and save version**. Check the display name and entries in **Approved resume**. The preview shows the wording. The PDF determines actual line and page breaks.
4. Choose **Download PDF**. Open the file locally and select its text. Look for the ongoing label, original description and skill order. No contact information is inferred. Classic uses the Vera fonts and fails on unsupported glyphs.
5. Choose **Create another draft**, accept both edits and approve. Switch back to version 1. Reopen the same comparison from Job matching. Verify both numbered versions. Keep a local copy before removing linked evidence. Deleting a linked source can delete the entire history.

## Trace one click

| Step | Code | What to explain |
| --- | --- | --- |
| 1 | [React](../../apps/frontend/src/app/login/tailoring.tsx) and [proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) | Each decision updates the revision. The final POST sends only that number. Hiding a button helps usability. The server must still enforce every rule. |
| 2 | [FastAPI](../../apps/backend/app/tailoring/router.py) and [review](../../apps/backend/app/tailoring/service.py) | A bearer session establishes owner scope. A row lock serializes approvals and decisions. The server checks the job, snapshot, confirmed facts and linked document again. |
| 3 | [Composition](../../apps/backend/app/tailoring/versions.py) | Recompute proposals from the pinned evidence. Compare every deterministic field, ignoring fresh random change IDs. Reapply the saved ranking. Pick original or proposed text using the recorded decision. |
| 4 | [Migration](../../apps/backend/migrations/versions/0012_versions.py) | Each version saves text and evidence IDs. A unique constraint prevents duplicate approvals. A series lock protects numbering across different drafts for the same comparison. The app role cannot update versions. |
| 5 | [Worker](../../apps/backend/app/tailoring/print_worker.py), [sandbox](../../apps/backend/app/documents/sandbox.py) and [renderer](../../apps/backend/app/tailoring/pdf.py) | The API returns 202 and a job ID. A worker claims a short lease, releases its DB transaction and sends text over a Unix socket. The isolated process measures words, wraps lines and embeds fonts. The worker must still own the lease to save bytes. |
| 6 | [Download](../../apps/backend/app/tailoring/router.py) | The browser polls job status and fetches the PDF with authorization. It creates a temporary browser URL and revokes it. Server copies expire after 15 minutes. A downloaded file remains on your device. |

## Predict, then debug

Tabs A and B both read revision 3. A changes a decision to create revision 4. B sends revision 3. Predict the response. **409** means B must reload and review the new decision. Now both submit revision 4 together. Expect one 201 and one 409. Inspect [the concurrent test](../../tests/integration/session_scenario.py). A revision comparison by itself would allow both requests to read 4 before either writes.

If approval succeeds but download fails, inspect the job state first. A queued job points to worker availability. A failed job could mean an unsupported character or an unavailable sandbox. Retry with synthetic ASCII text and check sandbox health. Avoid printing real document contents or tokens. See [renderer tests](../../apps/backend/tests/test_versions.py) for a reproducible missing-glyph case.

## Interview practice

**Why store approved text if source IDs are available?** IDs help explain the claim. A stored snapshot preserves reviewed wording and ordering even when code or profile data changes. It costs storage and requires deletion rules. Rebuilding from the latest facts could produce wording the person never approved.

**Recall check** — What expires, what stays, and who may retrieve it? The PDF job expires after 15 minutes. The approved version remains while its source chain exists. Only the authenticated owner can retrieve either through the app.

Read [PostgreSQL row locks](https://www.postgresql.org/docs/current/explicit-locking.html), [ReportLab canvas](https://docs.reportlab.com/reportlab/userguide/ch2_graphics/) and [the design decision](../decisions/0011-approved-versions.md).
