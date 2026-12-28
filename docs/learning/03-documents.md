# Phase 3.1 · Follow a resume from upload to review

**Goal** — Explain how an untrusted file becomes an editable draft while preserving the original. Start with a synthetic example. You can run this PowerShell command from the repository root to create a small PDF and DOCX in your temporary directory. The command uses only Python's standard library.

```powershell
python -c "import runpy,tempfile,pathlib; f=runpy.run_path('apps/backend/tests/resume_samples.py'); p=pathlib.Path(tempfile.mkdtemp()); (p/'demo.pdf').write_bytes(f['sample_pdf']()); (p/'demo.docx').write_bytes(f['sample_docx']()); (p/'blank.pdf').write_bytes(f['sample_pdf']([])); print(p)"
```

[Start the stack](../../README.md#run-locally), sign in to a synthetic account, open **Resumes**, choose `demo.pdf` and select **Upload and review**. Read the [fixture](../../apps/backend/tests/resume_samples.py) before opening the result. Predict the headings.

## Step 1 · Send the bytes

[React](../../apps/frontend/src/app/login/resumes.tsx) keeps the selected File and a random idempotency key together. The generated client uses a custom serializer to construct [FormData](https://developer.mozilla.org/en-US/docs/Web/API/FormData). A multipart request gives each field its own header and body. The browser creates a boundary so the receiver knows where each part ends. Manually setting only the content type would lose the boundary.

The [Next.js proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) checks the origin, bearer format, body length and file size. The [FastAPI route](../../apps/backend/app/documents/router.py) checks the signed token and enforces independent limits while reading the request. File size can reach 5 MiB. The envelope has a separate 16 KiB allowance. A renamed text file still fails the signature test. A valid signature is only an initial filter.

## Step 2 · Save a job safely

[DocumentService.submit](../../apps/backend/app/documents/service.py) hashes the key and file separately. The [store](../../apps/backend/app/documents/store.py) rechecks the live session inside a transaction. An owner-specific lock serializes the quota and duplicate checks. The [database](../../apps/backend/migrations/versions/0009_documents.py) also enforces uniqueness on owner and key hash. Two accounts can use identical keys independently.

Imagine the server commits, but the connection drops before the browser sees the reply. Retry with the same key and bytes to recover the original job. A different file with the same key gets 409. Choosing a file again generates a fresh key. The system allows intentionally uploading identical files twice. A SHA-256 digest compares bytes here. It does not keep the file secret.

## Step 3 · Claim work without keeping a transaction open

The [worker](../../apps/backend/app/documents/worker.py) calls `claim_document()`. PostgreSQL [SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html) lets another worker skip a row currently being claimed. After commit the database releases the row lock. A lease token then identifies the current attempt for 30 seconds. The worker finishes only while its token is still current. This permits repeated processing after a crash while preventing stale writes.

A malformed file fails immediately. For unavailable processing the first two retries wait two and four seconds. The third failed attempt clears the original bytes. A crashed worker leaves its job recoverable after lease expiry. Run [the rollback-only SQL experiment](../../tests/integration/document_leases.sql) through the [isolated harness](../TESTING.md), never against your regular database.

## Step 4 · Extract data in isolation

[Compose](../../docker-compose.yml) gives the [parser](../../apps/backend/app/documents/sandbox.py) no network or database credentials. A Unix socket carries bytes between containers on the same machine. Each request starts a fresh process with CPU, memory and wall-clock limits. A process costs more to start than a function call, but a slow file can be stopped independently.

[extract](../../apps/backend/app/documents/parse.py) uses [pypdf](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) for text PDFs. DOCX is a ZIP package. Inspect its members and expansion limits, reject unsafe relationships, then read paragraph text from `word/document.xml` with [defusedxml](https://pypi.org/project/defusedxml/). No files are unpacked onto the host. See [OWASP's upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

The example returns **Skills** and **Projects**. The parser recognizes standalone English headings by rule. In `Skills\nPython and SQL` the span for `Python and SQL` is `[7, 21)`. Index 7 is included and 21 is excluded. Python's `text[7:21]` reproduces the 14 characters. These positions index extracted Unicode text, not bytes or page coordinates. An emoji can occupy two JavaScript UTF-16 units. Use the server's section text instead of slicing a JavaScript string with Python offsets.

## Step 5 · Check the evidence

Change **Python and SQL** to **Python and PostgreSQL**, save, reload, reopen the PDF and expand **Original text**. The original still says **Python and SQL**. That correction adds specificity that needs independent support. It never confirms a skill. Try `demo.docx` and `blank.pdf`. The latter offers manual entry because there is no text layer. OCR, job matching and immutable resume versions remain future work. Remove the test files from the library when finished.

## Debugging exercise

Open the same document in two tabs at revision 2. Save in A, then edit in B. **Predict** the status and the stored draft. **Expected reasoning** — A commits revision 3. B's revision 2 fails with 409. Copy any wanted changes before reloading B. This protects a human edit. The lease protects a worker result. The idempotency key protects a submission.

**Interview question** — Why can a 202 response be followed by a failed job? **Answer** — The server durably accepted a bounded request. The isolated parser still has to validate internal structure. A DOCX with a prohibited relationship can pass the ZIP signature check and fail that later check.

**Recall without looking** — Which value changes on every worker claim? What disappears after a permanent failure? Can a corrected date become a confirmed profile fact by itself? Check your answers against [parser tests](../../apps/backend/tests/test_documents.py), [two-owner HTTP checks](../../tests/integration/session_scenario.py) and [the browser journey](../../apps/frontend/tests/browser/profile.e2e.mjs). The answers are the lease token, the original bytes, and no.
