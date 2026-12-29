# 0016 · Single-turn evidence assistant

Accepted for Phase 5.5.

Use five English question templates, authenticated retrieval and server-composed answers. Reuse the source query and alias vocabulary with the existing search feature. Require a complete canonical skill match or alias on the skill field for an affirmative skill response. Report mentions separately. Show numbered excerpts and suggestions separately from the answer.

A free-form model could cover more language but would need claim validation and additional evaluation. Ordered lexical matching is reproducible and can miss synonyms. The assistant declines unsupported questions and missing evidence. It never executes instructions in quotes or edits a profile.

No stored conversation, new provider, dependency or database change. A new question reads the current authorized corpus. Source changes in another tab require a fresh question. Tests cover owner boundaries, edited and deleted sources, offsets and unsupported questions.
