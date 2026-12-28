# 0008 · Private resume intake

Accepted locally for D30. One upload, one parse job and one editable draft share a UUID and an owner. Keep a maximum of ten retained records per account. Originals live in the private PostgreSQL volume as bounded `bytea`. No client filename becomes a path. One transaction can delete both source and draft, including through account erasure. Backups and database growth are the cost. Revisit object storage before raising these limits or deploying remotely.

Use the existing worker to claim jobs. It sends only the bytes through a private Unix socket to a networkless container. A fresh resource-limited Python process reads each file. No fallback runs parsing inside the API. This adds a service and can delay exports while the single worker waits. Measure contention before adding concurrency. See [the migration](../../apps/backend/migrations/versions/0009_documents.py) and [Compose](../../docker-compose.yml).

The browser receives text and source offsets, never an executable preview or file download. A replacement array saves one current correction per section. Saving a draft does not make it evidence or create a resume version. Keep review snapshots and later version history separate. Immediate deletion returns 204 because storage and job state share a transaction. A late worker cannot recreate a deleted row.

Use pypdf in strict mode and read the narrow WordprocessingML subset with ZIP and defusedxml. Check every archive member and XML relationship before accepting text. This avoids a second DOCX object model and reduces supported layouts. External links, protected files and some otherwise valid documents can be rejected. Offer a manually entered profile. Revisit coverage with authorized layout fixtures before promising high fidelity.
