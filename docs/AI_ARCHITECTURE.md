# AI, retrieval and scoring

Phase 6.5 uses [structure-v1](../apps/backend/app/practice.py). English templates combine reviewed topics with difficulty instructions. The first matching phrase per criterion is shown verbatim. The plan keeps the earliest suggestion for each missing cue. This local heuristic can miss paraphrases or match negated statements. It estimates neither answer correctness nor employability. No inference service receives answers.

Phase 5.5 implements [template answers](../apps/backend/app/retrieval/assistant.py). Five question types select the evidence source. Ordered token sequences and single-token catalog aliases support mentions. A skill answer requires a full match on a confirmed skill field. Unsupported questions and missing evidence yield an explicit refusal with no citations. Semantic ranking remains separate from the assistant. References to planned generation below concern free-form model output. See [ADR 0016](decisions/0016-evidence-assistant.md).

Phase 3.1 uses [local heading rules](../apps/backend/app/documents/parse.py). Phase 3.2 adds [coverage scoring](../apps/backend/app/matching/score.py). Phase 4 adds [evidence-based wording](../apps/backend/app/tailoring/propose.py), [optional skill ranking](../apps/backend/app/tailoring/gateway.py), approval and rendering. Phase 5 adds [lexical retrieval](../apps/backend/app/retrieval/rank.py) and optional [semantic and hybrid ranking](../apps/backend/app/retrieval/semantic.py). Generated answers remain planned. Similarity never confirms a fact.

The rank-v1 prompt asks for a permutation of catalog indices. Only the canonical skill names, positions and reviewed priority groups enter the model input. The application limits input to 20 skills and requests at most 128 generated tokens in a 2,048-token context. Invalid output, missing configuration or a timeout uses the original priority ordering. The user reviews each edit. See [ADR 0010](decisions/0010-factual-proposals.md).

The first local implementation uses selected facts from a retained review, optionally requiring matching terms in a reviewed upload. Selected jobs and internships are treated as relevant by user choice. In upload mode the role and employer must both appear. Complete elapsed months are counted after merging overlaps. Education can show a literal qualification match. Location and eligibility remain unknown for manual review. No protected attributes are inferred. See [ADR 0009](decisions/0009-job-matching.md).

## What counts as evidence

Keep three states distinct. Extracted candidates are editable guesses. Confirmed profile facts are user assertions with stable IDs and source spans. Advice and generated text are proposals. Only confirmed facts may support qualifications. A job requirement establishes employer demand only.

1. Stream authorized input into private quarantine. Isolate parsing, recover section headings, text, offsets and warning flags. Preserve original text. Try rules and aliases first. If text is absent or uncertain, offer correction or manual entry.
2. Present grouped candidates for review. Distinguish internships, ongoing projects, completed projects and proposed work. Save a verified snapshot only after confirmation.
3. Segment jobs by headings and obligation words. Preserve required, preferred and unclear distinctions. Keep conflicting or uncertain requirements visible. Canonicalize skill aliases by case folding and curated mappings with token boundaries. Preserve distinctions such as Java and JavaScript, C and C++.
4. Suggest edits only against pinned inputs. Each changed claim must cite allowed facts. Compare numbers, dates, employers, titles, credentials and completion status against those facts. Reject new metrics or unsupported assertions. A matching ID alone cannot establish semantic support. Flag ambiguous entailment for review or keep original text. Recommendations never become facts automatically.
5. Require an explicit decision on each change. Revalidate the final version, including unchanged text, during approval and export. No automatic publishing or contact.

## Matching policy v1

A transparent estimate of resume coverage. Display **Application estimate. Employers use their own criteria. This does not predict shortlisting.** Show source snippets, counts, absent evidence and warnings alongside the number.

| Component | Base weight | Calculation |
| --- | --- | --- |
| Required skills | 50 | Fraction of distinct required canonical skills evidenced in this resume |
| Preferred skills | 15 | Same for preferred skills after removing required duplicates |
| Experience | 15 | Covered fraction of explicit minimum relevant months, capped at 1. Merge overlapping confirmed intervals and record evaluation date |
| Project relevance | 10 | Fraction of requested project topics supported by confirmed completed or explicitly ongoing work |
| Other keywords | 10 | Fraction of distinct reviewed job terms found after excluding skills and stop words |

Normalize over applicable, assessable components using `100 × sum(weight × coverage) / sum(weight)`. Round once to two decimals. Exclude unassessable components with reasons. Return null when there is no denominator. Show calculated coverage weight to prevent a sparse comparison being read as comprehensive. A known required skill absent from the version counts as zero for that skill. If present in the pinned profile, label it omitted. Otherwise label it unverified or missing from available evidence. Show skills-only score using the first two rows. Education, location and eligibility are separate evidence checks with met, possible mismatch or unknown outcomes. Never infer protected attributes or reject a person.

**Worked example** — A posting requires Python and SQL and prefers Docker. The resume shows Python, the profile also confirms SQL, and neither mentions Docker. No other dimensions apply. The score is `100 × (50 × 1/2 + 15 × 0) / 65 = 38.46`. Adding the verified SQL project makes it `76.92`. Recommend learning Docker separately. These are synthetic calculations, not measured employer outcomes. Preserve policy version, input revisions, date and explanation. Do not compare trends across policy versions without labeling them.

In Phase 5, show semantic project and experience matches as cited suggestions. Compare hybrid ranking against the lexical baseline before changing weights or granting credit. A similar sentence cannot prove a required skill.

## Provider contract

| Port | Inputs | Output |
| --- | --- | --- |
| `generate` | Versioned prompt, delimited evidence, allowed fact IDs, token and time limits | Text plus usage metadata |
| `generate_structured` | Same and Pydantic schema | Validated object or typed failure |
| `embed` | Bounded text batch and model revision | Finite vectors of configured dimension |
| `stream` | Generation request and cancellation signal | Optional provisional text events. Buffer and validate before persistence |

A policy gateway chooses a capable adapter from locally enabled options, checks consent per purpose and field, removes unnecessary personal identifiers and records metadata only. Store prompts in version control alongside schemas and synthetic regression examples. Reserve output tokens and a safety margin before filling the context window. Prefer fewer complete passages to truncating evidence. Limit concurrent requests and total tokens per user.

Start with a configurable 60-second generation deadline, at most two transient retries inside the budget, bounded exponential backoff with jitter and respect for `Retry-After`. Avoid duplicate generations on ambiguous completion. Fail closed on schema, policy or consent violations. If a model is unavailable, offer deterministic ordering, templates or cited search results and label the mode. An external fallback is never implicit. No model has tool, filesystem, SQL or network authority.

## Retrieval data flow

```mermaid
flowchart TB
    A[Authorized source revision] --> B[Section chunks with offsets]
    B --> C[Local embedding adapter]
    C --> D[(Private vectors)]
    B --> E[(Full-text index)]
    Q[Question and verified actor] --> F[Resolve allowed sources and current revisions]
    F --> G[Scoped lexical and vector queries]
    D --> G
    E --> G
    G --> H[Rank fusion, deduplication and token budget]
    H --> I{Enough support}
    I -->|No| J[Explain missing evidence]
    I -->|Yes| K[Generate from delimited passages]
    K --> L[Validate claims and accessible citations]
    L --> M[Answer or abstain]
```

Start with section-aware chunks around 350 tokens, 40-token overlap and stable source offsets. Test these hypotheses. Retrieve up to 20 per channel with owner and source filters applied inside each query. Fuse by summing `1 / (60 + rank)` for each list containing a passage. Deduplicate overlapping text and pass at most five passages within budget. Calibrate sufficiency on labeled queries. Cite document revision, section and offsets. Recheck access at answer time, suppress stale responses, and purge derived chunks on erasure. Conversation history is untrusted context. See [evaluation and release gates](TESTING.md).
