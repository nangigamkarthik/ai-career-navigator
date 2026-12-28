# 0007 · Versioned career profiles

Accepted for P21. Profile basics, six manual entry types, a shared read-only catalog and explicit confirmation are local. No AI provider receives content. A user confirmation means that person reviewed the claim. It establishes no third-party verification.

## Storage and ownership

The [logical dictionary](../DATABASE_DESIGN.md) describes six different fact shapes. The first implementation uses one row per fact in `profile_facts` and a collection discriminator. A Pydantic model validates each collection, including merged partial edits. PostgreSQL stores typed identifiers, timestamps, revision and owner beside the JSONB fields. A generated skill UUID provides a real foreign key and owner-level uniqueness. Every claim has a stable ID. A manual source is identified by that ID, revision and user assertion. Imported document offsets are future work.

This design shares one edit and review path across six small collections. It trades database-level constraints on every field for application validation and fewer joins. Revisit individual tables and indexes when cross-profile reporting or search requires them. The editor caps a profile at 100 entries and a preference list at 12 items. It loads the 60-entry starter catalog for local filtering. The API also offers bounded cursor pages.

## Transactions and authorization

The API verifies the bearer, then `profile_scope` holds the matching live session under a shared lock. Transaction-local PostgreSQL settings carry owner and family into forced row-level security policies. Application queries additionally filter by owner. Missing scope or an invalid session yields no rows. The worker has no direct profile permissions. Check out a fresh scoped transaction for each operation.

Revision zero denotes the unsaved profile. A unique owner index arbitrates simultaneous first saves. A single aggregate revision protects every subsequent operation. Fact writes and review acquire a profile row lock before checking the expected revision. This may reject independent edits in different sections. The trade-off is that a review cannot silently combine two different versions of the profile.

## Evidence lifecycle

A review snapshots exactly the selected, owned IDs with their source, content, status and confirmation time. Proposed projects are planning items. Ongoing projects stay ongoing. A later edit clears the current confirmation, and the prior immutable copy retains its original wording. Deleting an entry explicitly removes whole saved reviews referencing it rather than rewriting any snapshot. Account erasure cascades through the profile. The existing account JSON v1 contains identity and saved settings only. Profile export requires a separately versioned format and a larger storage limit.
