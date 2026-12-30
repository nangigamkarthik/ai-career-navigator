# 0017 · One application per job series

Accepted for Phase 6.1.

Pin each tracker record to its original confirmed job revision and deduplicate by owner and job series. Repeated saves reopen the original application. The user must explicitly stop tracking before starting another attempt for the same series.

Keep a revision counter and derive the status from the latest event. Advance the revision conditionally and append the event in one transaction. The application role can insert and read events. It cannot edit or delete individual events. Deleting an application cascades to its history. Deleting a posting series cascades to tracking because the posting supplies the required role and company. Warn before either deletion.

Use one filtered collection for board and table. History records manual updates in server time. No automated applications, messages, contact data, backdating, scheduling or resume attachment in this increment.
