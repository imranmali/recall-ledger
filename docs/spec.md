# Behavioral specification

## Authority and storage

A principal owns a personal workspace and may hold memberships in shared workspaces. A client grant binds principal, permitted workspaces/projects, operations and expiration. Effective access is the intersection of grant and current membership. A project organizes records inside one workspace. Tags and sources never grant access. Shared administrators can administer shared records. Private data stays inaccessible through the application even to team administrators. Infrastructure operators with database access are inside the trust boundary.

Store a stable memory ID, workspace, author, status, project associations, source locator, recorded time and revision. Each revision records body, effective-from and optional exclusive effective-until. Store links by ID, membership changes, indexing jobs, deletion tombstones and redacted audit events separately. Store embeddings with model version and revision. Rebuild every search representation from primary data.

## First API slice

REST routes below are proposed contracts. MCP adapters translate the same operations through one authorization service. Caller identity always comes from authentication.

| Operation | Inputs | Result and failure contract |
|---|---|---|
| POST /v1/memories · remember | body, source, project, optional effective date, idempotency key | 201 with ID and revision. Same key and body returns original result. A different body with that key returns 409 |
| GET /v1/memories/{id} · get | ID and optional revision | Text, timestamp and source visible in that revision. Return indistinguishable 404 for missing and inaccessible IDs |
| PATCH /v1/memories/{id} · update, append | expected revision and replacement or appended text | Atomic revision increment. Stale precondition returns 412 with no write |
| POST /v1/search · recall | query, project, optional as_of and limit | Ordered results containing ID, revision, source, excerpt and retrieval mode. Return an empty list if no evidence qualifies |
| DELETE /v1/memories/{id} · forget | ID and expected revision | Trash the record immediately across all read surfaces. Restore creates a new revision subject to current permissions |
| POST /v1/memories/{id}/share · share | destination, expected revision and approved preview | Move stable ID atomically. Only revisions approved for that audience become readable. Recheck source and destination permissions at commit |

Use cursor pagination with a stable tie-breaker. Reject malformed effective intervals and out-of-scope projects before persistence. Historical recall applies current authorization before filtering by effective time. Corrections retain recorded time so a later audit can distinguish “true then” from “known then.” Conflicting canonical claims without a resolution return both sources with an ambiguity indicator.

## End-to-end acceptance cases

1. Capture the same request twice after a client timeout. Another client sees one memory and one indexing job for that revision.
2. Disable embeddings. Capture succeeds, an exact ticket is immediately searchable, and the response labels lexical mode. On recovery process the newest revision and discard stale jobs.
3. Edit the same record from two clients using the same revision. Exactly one edit succeeds. Both clients can retrieve the winning version.
4. Share a corrected record, then unshare while an indexing job is running. Members cannot retrieve the private draft, previous private revisions, cached text or graph neighbors. An already downloaded copy is outside server control.
5. Remove a member with an open session. The next request, including export or context projection, checks fresh authorization. Counts and snippets obey the same filter.
6. Trash a cited decision. Search, capsules, digests and exports cease returning its content. An authorized restore reindexes it. Purge removes bodies, history and derived content. Record backup expiry and reapply deletion markers on restore.
7. Generate a bounded prompt projection twice. Stable slot order and identical inputs produce identical bytes. Duplicate slots, truncation and invalid entries are surfaced. Treat retrieved text as quoted user data. Publishing a trusted slot requires an explicit human action.
