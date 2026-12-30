# Phase 6.5 · Build a mock interview you can resume

**Goal** — Give a student a question tied to a real job requirement, explain the feedback and preserve each submitted answer exactly once per question.

## 1. Find the source

Create a synthetic posting in **Job matching** with the title **Test analyst** and a line reading **Required: Postgres**. Confirm that Postgres is a skill before saving. Open **Mock interview**, pick that job, choose **Mixed** and **Hard**, then start.

The [React panel](../../apps/frontend/src/app/login/practice.tsx) sends the job ID, category and difficulty through the [private proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts). The [FastAPI routes](../../apps/backend/app/matching/router.py) validate the request. The [store](../../apps/backend/app/practice_store.py) loads the latest confirmed version inside the signed-in user's transaction. A client cannot supply a different owner's ID or write its own feedback.

## 2. Trace the question

Open [questions()](../../apps/backend/app/practice.py). It prefers required topics, removes duplicates and cycles through available topics. A posting with no supported topics uses its title, labeled in the panel. A mixed interview gives one technical, behavioral, HR and project question. A focused one gives three prompts of one type. Starting again with the same settings repeats the material for rehearsal.

Easy asks for a concrete example. Medium adds reasoning. Hard adds a comparison. These levels change the explanation expected from you. They have no measured relationship to an employer's actual difficulty.

## 3. Predict the feedback

For the technical question, try this synthetic response.

> For example, I tested a query.

Predict which cues will appear before submitting. Then compare the result with [evaluate()](../../apps/backend/app/practice.py).

**Expected** — “For example” and “tested” give two of four cues. The plan asks for reasoning and a trade-off. For a hypothetical second attempt, try “For example, I would test a join on two tables because a missing key can hide rows. An alternative is a left join, which keeps unmatched rows but requires handling nulls.” Verify the SQL yourself. Never present a hypothetical example as work you performed.

**Debugging exercise** — Try “For example, I never tested it because I had an alternative.” Why can this hit all four checks? The regular expressions see phrases and miss negation. A structure cue is weak evidence. Assessing quality would require reviewed examples and separate evaluation, such as checking false positives and missed cues against human labels.

## 4. Reload and resume

After one answer, reload, return to **Mock interview** and select **Resume practice**. The revision starts at 1. Subtract 1 for the number answered. With revision 2, the next Python list index is 1, which is question two. The final submission also records the end time. Review the preparation plan and open the saved answers. Remove the session when finished. Unsubmitted text disappears when you leave.

The [migration](../../apps/backend/migrations/versions/0018_practice.py) stores a small ordered JSONB array alongside owner, job, revision and timestamps. [ADR 0021](../decisions/0021-practice.md) explains the trade-off. Read the PostgreSQL guides to [row locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS) and [JSON types](https://www.postgresql.org/docs/current/datatype-json.html) and the Python guide to [regular expressions](https://docs.python.org/3/library/re.html).

## 5. Explain a failure

**Interview question** — A student double-clicks Submit. How do you prevent a skipped question?

**Answer** — The database locks the session row before the service checks the question ID. The first request saves the answer, feedback and revision together. The second sees the new state and returns it for the same normalized text. Different text conflicts. A disabled button improves usability, while the transaction also covers retries and two tabs.

Trace the [race test](../../tests/integration/session_scenario.py) in `check_practice`, the [rubric tests](../../apps/backend/tests/test_practice.py) and the [Chrome flow](../../apps/frontend/tests/browser/profile.e2e.mjs). See [test commands](../TESTING.md) and [more interview prompts](INTERVIEW_PREP.md).

**Recall** — What survives a refresh? Why can deleting a session return 409? What does four of four mean?

Submitted answers survive. A stale delete could discard newer work. Four of four means the expected phrases were present. It says nothing about factual correctness or hiring success.
