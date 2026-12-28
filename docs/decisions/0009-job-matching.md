# 0009 · Reviewed postings and dated evidence comparisons

J31 uses synchronous, bounded local extraction. The user confirms source-linked requirements before comparing. PostgreSQL stores a new row for each revision with requirements in JSONB. The API serializes revisions per series and rejects a superseded base. JSONB keeps review atomic but makes cross-posting analytics harder. Revisit normalization when analytics arrives.

The Phase 4 resume version editor is pending. For now, select entries from the latest retained profile review and optionally pin an upload revision. Store the selected IDs, policy, UTC date, score and cited excerpts. This supports revisiting a result without claiming that full historical resume drafts can be reconstructed. No AI calls or external data transfers occur.

Compare exact terms with curated aliases. Require the user to select relevant experience. Merge intervals and count complete elapsed months. Exclude uncertain priorities, ambiguous minimums and non-scoring checks. Store a null score when nothing applies. The method favors explainability and can miss context. See [the learning exercise](../learning/03-matching.md).
