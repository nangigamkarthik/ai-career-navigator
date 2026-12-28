# 0011 · Approved text and temporary PDFs

Accepted for Phase 4.2. A comparison owns a sequence of immutable versions. Each reviewed draft can produce one. Recompute the proposal from confirmed evidence before committing the selected wording, current display name and fact references. Keep the approval independent of rendering availability. Reuse the existing database queue pattern and isolated socket service.

The Classic renderer draws plain text with ReportLab instead of introducing an HTML engine, resource resolution and a browser runtime. This reduces layout flexibility and limits glyph coverage. Word spacing is normalized for print. Unsupported glyphs fail the job. A snapshot preserves text, with no promise of byte-identical output across renderer upgrades.

Owner-scoped PDF jobs expire after 15 minutes. Cleanup runs on worker polls. Version history follows source cascades, so deleting a linked upload, job or retained snapshot also removes dependent versions and temporary PDFs. The user's local downloads are outside this lifecycle. A per-comparison history avoids an extra resume-management screen. Independent resume collections, contact fields and pagination remain future work.
