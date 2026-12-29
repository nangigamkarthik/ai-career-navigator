# Phase 5.3 · Comparing career paths

**Goal** — Explain exactly why a skill counts, show which facts support it, and distinguish an empty review from a measured zero.

## Try it in the app

1. Use a synthetic account. In Career profile, add PostgreSQL as a skill. In Review, confirm only that skill.
2. Open **Account settings → Career paths**. The default comparison uses Backend development and Data analytics. Expect 1 of 5 and 0 of 5 respectively. Expand your view of the checklist before interpreting the percentages.
3. Set the second path to **Data engineering** and click **Compare paths**. Both examples include PostgreSQL, so both should show 20%. The skill row carries the first eight characters of its fact ID. The response contains the full ID.
4. Choose **Review profile**. Add SQL and confirm both SQL and PostgreSQL in the same review. Return to Career paths and compare Backend development with Data engineering again. Expect 20% and 40%. SQL and PostgreSQL are distinct catalog entries.
5. Use a suggested practice project as a learning idea. A project suggestion is not a new qualification. It never changes the profile or the estimate.

## Walk through one request

- [Account settings](../../apps/frontend/src/app/login/settings.tsx) opens the [comparison panel](../../apps/frontend/src/app/login/paths.tsx). React holds the current pair. Changing either dropdown clears the old result so it cannot be read under a different title.
- The [same-origin proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) requires a bearer token. GET loads the starter catalog and latest retained review. POST carries a review ID and two distinct path identifiers. The server owns the rubric.
- [FastAPI](../../apps/backend/app/matching/router.py) validates the request. [Career service](../../apps/backend/app/career.py) checks ownership and freshness in the scoped transaction. An unknown review returns 404. A retained but superseded one returns 409.
- The pure comparison function builds a dictionary of confirmed skill IDs and checks the reviewed claims against current entries. It walks each path in order, annotating each skill with a fact ID or a gap. A proposed project, a similar embedding or a job requirement earns no credit.
- The UI displays counts, an estimate, supporting facts, missing evidence and an illustrative project. No extra private records are created.

## Understand the method

The starter rubric gives each of five example skills equal weight. Coverage is 100 times documented skills divided by checklist size. A person who selected only PostgreSQL covers one of the five backend examples. This says nothing about their ability to build an API, depth of experience or chances of employment. These examples are project-authored study aids, not a market survey.

A dictionary makes lookups constant time on average. With F current facts, C catalog entries, R selected facts and S skills across the two paths, the comparison takes O(F + C + R + S) expected time. A repeated full scan of all facts for every skill would do more work. Equal weights are simple to explain. They cannot represent every role or employer.

## Debug and practice

**Predict** — A student confirms only an ongoing project describing Python. Does the backend score read 20%, 0% or Not assessed? **Not assessed**. There were no confirmed skill entries in that review. An unrelated explicitly reviewed skill would instead give a measured zero.

**Debug** — A user adds SQL and sees no change. Check whether the latest review includes SQL and whether the selected path lists SQL. Saving the skill alone does not confirm it. If an existing skill changed, confirm the updated entry again.

**Interview question** — Why validate a review ID even after the browser fetched it? A browser can submit arbitrary IDs. The server must restrict every lookup to the signed-in owner and guard against changes since selection.

**Recall** — How many unordered pairs can you form from nine paths? Nine times eight divided by two gives 36. [Unit tests](../../apps/backend/tests/test_career.py) exercise every pair. [Integration tests](../../tests/integration/session_scenario.py) exercise real ownership. [Chrome tests](../../apps/frontend/tests/browser/profile.e2e.mjs) cover the visible workflow.

References include [Python dictionaries](https://docs.python.org/3/tutorial/datastructures.html#dictionaries), [Pydantic model validators](https://docs.pydantic.dev/latest/concepts/validators/#model-validators) and [React controlled selects](https://react.dev/reference/react-dom/components/select).
