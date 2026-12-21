# Phase 0 lab · Can you defend a resume edit?

**Goal** — Explain service boundaries, relational modeling and consistency using the sentence “Built a SQL reporting project.”

## 1. Translate a feature into an invariant

A feature describes what a person can do. An invariant is a condition that must remain true even after retries, failures and concurrent edits.

- Feature — Approve a more concise project bullet.
- Invariant — Every exported claim is supported by confirmed facts belonging to this user. The original version remains recoverable.
- Counterexample — A model rewrites the sentence as “Led a team of five and increased revenue by 40%.” A valid JSON response does nothing to prove those numbers.

**Method** — Begin with a bad outcome. Work backwards to identify the data and checks needed to prevent it. This is why a proposal stores its original text, suggested text and supporting fact IDs.

## 2. Trace one request

Imagine a user approves change set C at revision 7. The [API contract](../API_DESIGN.md) defines `POST /api/v1/tailorings/{id}/approve` with `{"revision":7}`.

| Layer | What it knows | What it must decide |
| --- | --- | --- |
| Next.js review screen | Visible differences and user's choices | Show the exact change and avoid accidental submission |
| FastAPI router and Pydantic schema | HTTP, actor and expected field types | Is the request well formed and authenticated? |
| Tailoring service | Product rules and the unit of work | Does the actor own C, is revision 7 current and is every claim supported? |
| Repository | SQL and relationships | Load only this owner's rows and conditionally update the expected revision |
| PostgreSQL | Constraints and atomic commits | Persist the approved state and new version together or roll both back |

**Why separate these layers?** You can test the evidence rule with in-memory examples before running a web server. Database tests still matter because an in-memory example cannot prove concurrent writes are safe.

## 3. Read the ER diagram

Find `RESUMES ||--o{ RESUME_VERSIONS` in [the database design](../DATABASE_DESIGN.md). Two bars mean exactly one. The circle and crow's foot mean zero or many. A resume is a folder for versions. Each version belongs to one resume.

- **Primary key** identifies a row. Version number 2 alone is ambiguous because many resumes can have a second version.
- **Foreign key** requires a parent to exist. A composite reference using owner and resume prevents accidentally attaching one person's version to another person's resume.
- **Unique constraint** on resume and version number prevents two version 2 rows for the same resume.
- **Index** speeds up a lookup or ordering at the cost of storage and extra write work. Measure a query before indexing every field.
- **Normalization** keeps a skill's canonical name in one place. A join table records many users learning many skills. A frozen snapshot intentionally copies facts so later edits cannot silently rewrite history.

## 4. Predict a race condition

Two tabs load revision 7. Tab A rejects a proposal and saves revision 8. Tab B still shows revision 7 and tries to approve. What should the server do? What if it creates a version and crashes before marking the change set approved?

<details>
<summary>Check your reasoning</summary>

Return 409 on the stale revision. Reload the current diff and ask for review before approval. A disabled button in Tab A cannot control Tab B. Use a conditional update or lock inside a transaction so the revision cannot change between checking and writing. Insert the immutable version and mark the change set approved in the same transaction. A failure before commit rolls back both. A unique change-set reference prevents a second approved output.

</details>

## 5. Calculate before automating

Required skills have 50 points of weight and preferred skills have 15. A job requires Python and SQL and prefers Docker. Only Python appears on the resume. SQL is verified in a separate project. There are no other assessable dimensions.

1. What is the estimate before and after adding the SQL project?
2. Should deleting the preferred requirement have the same effect as proving Docker?
3. What if the job contains no assessable requirements?

<details>
<summary>Answer key</summary>

1. Before, 25 out of 65 gives 38.46%. After, 50 out of 65 gives 76.92%. Moving evidence onto the resume changes coverage while the underlying skills stay the same.
2. After adding SQL, removing the preferred requirement gives 50/50. Proving Docker gives 65/65. Both display 100% but the evidence and denominator differ. Display the breakdown.
3. Return an unavailable score with a reason. Zero would communicate a measured mismatch. See [scoring policy](../AI_ARCHITECTURE.md).

</details>

**Teach it back** — Explain how an edit travels through the system, why a model cannot approve it and which database constraint stops duplicate versions. Then draw the flow again without looking.
