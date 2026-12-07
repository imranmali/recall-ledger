# Implementation blueprint

## Request and background work

```mermaid
flowchart TD
  M["MCP client"] --> A["Authorization and scope"]
  W["Web or CLI via REST"] --> A
  A --> S["Memory service"]
  S --> P["PostgreSQL records and outbox"]
  P --> J["Index worker"]
  J --> E["Approved embedding provider"]
  J --> I["Versioned search index"]
  S --> I
```

Resolve identity and project before each operation. Start a database transaction with transaction-local identity and audience settings. The application role may neither own the tables nor bypass row security. Migration and backup roles are separate. All clients use the same service for mutation, authorization, validation and source citation.

## Proposed persistence model

| Relation | Keys and constraints | Access or lifecycle property |
|---|---|---|
| workspace, membership, client_grant | Stable workspace ID, unique principal membership, grant revision and expiry | Effective permissions require a live principal, current membership where applicable, and operation/project intersection |
| project, project_alias, memory_project | Unique slug within workspace, unique alias within its scope | Require same-workspace associations. Resolve aliases before writing |
| memory, revision | Stable memory ID, unique increasing revision per memory, current revision FK | Track author, audience, publication boundary, status, effective interval and recorded-at. Enforce start before end |
| source, relationship | Source locator and connector ID scoped to audience, endpoints reference real memories | Resolve endpoint access in each direction before exposing labels or counts |
| request_key | Principal, client, operation and key uniquely identify one request | Persist request fingerprint and result in the write transaction. Reauthorize before returning replayed content |
| outbox, embedding | Unique job per memory/revision/model/action, lease expiry and attempt count | Claim bounded batches. Publish vectors only if revision and visibility still match |
| audit, deletion_marker | Event ID, operation, actor, scope, timestamp and opaque target | Separate access and retention from memory text. Keep a recoverable deletion ledger outside the recovery timeline |
| connector_checkpoint, reminder_delivery | Scoped provider cursor, unique event or scheduled occurrence | Advance cursor after durable writes. Repeated scheduling resolves to the same logical occurrence |

Resolve a search hit to (memory ID, revision ID) before returning it. Source content can disappear or change upstream. Display the stored locator and recorded date, and distinguish a broken external link from a missing local revision.

## Write transactions and failures

1. Authenticate and authorize. Validate field sizes, supported encoding, scope, effective dates and referenced objects before work is queued.
2. Create or lock the scoped request-key row. A repeated body receives the original successful outcome subject to current access. A changed fingerprint receives a conflict.
3. Compare the expected revision, append the new revision, update the current pointer and write outbox/audit rows in one transaction.
4. Acknowledge after commit. On a lost response the client retries with the same key. A failed transaction may be retried in full.
5. Workers use bounded retries with backoff and a dead-letter state. An operator can replay after repairing the provider. Deleting, moving or editing the memory invalidates old work.

Use structured REST errors with stable types and correlation IDs. Proposed mapping: 400 invalid input, 401 expired or missing authentication, 403 missing operation scope, 404 absent or invisible object, 409 key conflict, 412 stale revision, 429 resource budget and 503 unavailable authority service. MCP tools should preserve the actionable category in tool results while respecting transport-level authentication challenges. Never echo memory text in a diagnostics response.

## Schema evolution

Version exports independently of APIs, models and DB migrations. Ship additive schema first, backfill in restartable batches, record counts and failures, then switch reads. Keep an old-reader compatibility window until the operator completes restore rehearsal. Destructive cleanup is a later migration. Imported data enters a staging area with manifest version, checksum, record count and validation report. Reject invalid references, unknown required fields, namespace collisions and implicit widening of audiences. Default foreign content to a personal staging workspace, with a preview before commit. Verify IDs and revision links in an export–import round trip into a blank instance.

## Retrieval experiment

Keep exact-ID matching deterministic. Limit candidates by authorized project and effective time. Compare lexical, exact filtered vector and approximate vector retrieval; log hit quality and latency for both broad and narrow authorized subsets. Fuse ranks with a documented constant and deterministic ID tie-breaker. Exclude stale embeddings and hidden revisions before output. Return fewer hits if the authorized pool is exhausted. Record model and corpus versions separately. For an as-of query select claims whose effective interval contains the instant. A separate future recorded-time parameter would answer what the system knew at that time.

For prompt context, order approved slots, normalize serialization, cap the byte budget and report omissions. Scope the cache key to audience and effective authorization generation, model-independent content version and contract version. A cache hit still requires a live grant. Evict or rebuild any summary that depends on a changed source revision.
