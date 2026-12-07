# Implementation backlog and release decisions

These packages are scoped for a single developer. Each row can become a tracking issue. Complete a dependency when its evidence is reproducible. Sequence represents dependencies, not a staffing or calendar commitment.

| ID | Depends on | Deliverable | Done when |
|---|---|---|---|
| P0 | Owner input | Redacted baseline questions, data boundary, two named clients, spend ceiling | Record where the reference deployment suffices or fails, and decide whether independent development earns its maintenance cost |
| A1 | P0 | Local Compose topology, pinned DB/extension, repeatable migrations and seed fixtures | Bootstrap twice in clean environments and document observed resource use |
| A2 | A1 | Scoped identity, grants, pooled-connection isolation and revocation | Cross-principal access matrix passes through actual runtime DB role |
| A3 | A2 | Capture/get/recall with revision citations, request keys and lexical identifiers | Concurrent duplicate saves and a lost response yield one record. Search works with embeddings offline |
| A4 | A3 | MCP transport, discovery and two-client personal demonstration | Save in the first client, cite from the second and deny a third identity. Publish redacted transcript |
| A5 | A3 | Append, correct, temporal history, trash/restore, minimal web UI and CLI | Conflict and historical-date fixtures pass through all relevant entry points |
| A6 | A5 | Versioned personal export/import and backup rehearsal | Restore a clean instance, compare canonical records and revision references, measure recovery time |
| B1 | A4 | Frozen bilingual and exact-ID benchmark with lexical baseline | Separate tuning and held-out sets. Record counts by language pair and provide raw rankings |
| B2 | B1 | Embedding jobs, retry/replay, model-version switch and rank fusion | Held-out gates in the delivery plan pass; a stale job cannot resurrect an earlier revision |
| B3 | A5, B2 | Classification suggestions, graph links, prompt projections and receipts | Contradiction remains visible, duplicate slots report ambiguity, graph traversal respects scope |
| C1 | A2, A5 | Membership, invitations, share preview, scoped revision history | Two users plus admin pass all read/write/history cases; audit preserves attribution |
| C2 | C1, B3 | Offboarding, exports, cache invalidation and derivative cleanup | Downgrade or remove membership during a pending export, warm search and queued summary; all honor revocation |
| D1 | A6, C2 for team use | One selected connector with dry run and redaction | Rescan after cursor expiry, replay pages, disconnect mid-sync and demonstrate no duplicate or unauthorized capture |
| D2 | D1 | Commitments, digest review, timezone scheduling and opt-in push | DST, cancellation, retry and revoked-visibility fixtures pass |
| D3 | D1 | Additional connectors, PWA and desktop distribution selected from actual usage | Each adapter passes its own conformance suite. Distribution includes reviewed notices, signed artifacts where required and an upgrade drill |

## Test layers and ownership

The implementer owns unit tests for effective intervals, rank fusion, grant intersections, pagination and DST. Integration tests run against real PostgreSQL/pgvector with the runtime DB role, exercising migrations, contention, rollback, replay and scoped filtering. Contract fixtures replay equivalent operations through REST, CLI and MCP. End-to-end journeys cover keyboard access, two authenticated clients and independent principals. An operator owns restore rehearsal and supplies recovery evidence. The product owner approves source scope, audience policy, provider budget and release claims.

A release candidate carries its migration path, rollback limitations, dependency and model inventory, machine-readable contract versions, known client limitations, evaluation report and operator runbook. CI should run fast contract and isolation tests on each change. Run real-client compatibility, restore and ranking replays before a relevant release. Keep synthetic and licensed fixtures in version control. Keep real user memories, credentials and external provider payloads out of test artifacts.

## Risks worth tracking

| Risk | Early signal | Response and release decision |
|---|---|---|
| Reference product already solves the pilot task | No significant failure on the ten representative questions | Stop parity work and compare the cost of extending upstream |
| Retrieval regresses for a bilingual minority or small project | Overall score rises while a language pair or restricted subset falls | Inspect per-slice results, preserve lexical fallback and hold model promotion |
| Shared history or inferred relationships reveal private content | A recipient learns even a title, count or previous excerpt | Block team release, invalidate derivatives and rerun every access surface |
| Cost grows with repeated imports or backfills | Retry rate, provider calls or oldest queued job rises disproportionately | Pause enrichment, cap concurrency and recalculate per-workspace spend |
| A connector or installer dominates maintenance | Client upgrades repeatedly fail acceptance or consume most operator time | Narrow the supported version matrix and defer the next integration |
| Restore meets uptime goals but resurrects removed access | A revoked grant or deleted source is visible in the drill | Keep traffic closed, replay suppression records and retest before opening |

## Launch sequence

Start with a synthetic local evaluation. Admit one owner and two named clients after A4. Use real personal data only after the owner has reviewed processing boundaries and recovery at A6. Invite a small team after C2, operator review and offboarding rehearsal. Expand connectors individually on evidence of recurring use. Publish measured claims with exact supported versions and update this backlog when a release gate or owner decision changes.
