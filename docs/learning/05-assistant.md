# Phase 5.5 · Answer with evidence

## Step 1 · Try a controlled experiment

In Career profile, confirm PostgreSQL in a review. Open **Account settings → Job matching → Career assistant**. Choose **Is PostgreSQL a confirmed skill?** and click **Ask assistant**. Expect a sentence ending in [1] and a quote of PostgreSQL. Open Source details. The profile record, field and revision tell you where to check the answer.

Change the question to **Which jobs mention PostgreSQL?** A confirmed skill alone cannot answer it. Add and confirm a synthetic job requirement using Postgres. Ask again. The job quote should preserve the original spelling even when a catalog alias resolves the query.

Try **Will I get hired?** The answer should decline and show no quotes. A profile and a posting cannot establish an employer's future decision.

## Step 2 · Trace the request

1. The [React form](../../apps/frontend/src/app/login/assistant.tsx) clears the previous answer as soon as the question changes. This prevents an old quote appearing to support a new question. See [React input state](https://react.dev/reference/react-dom/components/input).
2. The [private proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) forwards a POST body to the [FastAPI route](../../apps/backend/app/matching/router.py). [Pydantic validation](https://fastapi.tiangolo.com/tutorial/body/) limits length and rejects unexpected fields. The caller cannot choose an account.
3. [parse](../../apps/backend/app/retrieval/assistant.py) recognizes a question template and extracts the topic. The [retrieval service](../../apps/backend/app/retrieval/service.py) selects authorized rows before matching. Eligible records are confirmed profile facts excluding proposed work, the 20 most recent approved resumes and confirmed latest job requirements.
4. [compose](../../apps/backend/app/retrieval/assistant.py) compares ordered tokens in one field. The skill question additionally requires the entire canonical skill or its recognized alias. JavaScript cannot satisfy Java. Multiple passages from one record count once. The response includes up to five numbered examples and a separate suggestion.

## Step 3 · Debug a citation

Suppose a job says `Need Postgres`. In Python, `text[5:13]` is `Postgres`. The start is included and the end is excluded. The screen displays characters 6–13. The requirement begins five characters into the posting, so losing that offset would point to the wrong words. Compare the original slice with the quote in the [API scenario](../../tests/integration/session_scenario.py).

**Prediction** — A posting says “SQL is not required.” Should it appear for “Which jobs mention SQL?” Yes. It mentions SQL. It cannot establish that SQL is mandatory or that the user knows it. Check the [negative wording test](../../apps/backend/tests/test_assistant.py).

## Step 4 · Explain the trade-off

Retrieval-augmented generation usually supplies retrieved passages to a language model. This implementation uses retrieval and fixed sentence templates. It needs no model, keeps records local and makes claim rules inspectable. It misses paraphrases and does not support follow-up conversation. Semantic search remains available separately. See [ADR 0016](../decisions/0016-evidence-assistant.md).

**Interview question** — Can a valid citation still mislead? Yes. A quote can be authentic but come from an employer or describe unfinished work. Restrict the source type, preserve status and make only the claim that the record supports.

**Recall check** — What changes when you edit a confirmed project? Its confirmation is cleared. A fresh project question must exclude it until reconfirmation. Previously approved resume text may remain available separately. Ask again after changes because displayed answers are snapshots.

[Browser walkthrough](../../apps/frontend/tests/browser/profile.e2e.mjs) · [Verification](../TESTING.md) · [Interview practice](INTERVIEW_PREP.md)
