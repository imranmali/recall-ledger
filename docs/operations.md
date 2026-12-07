# Operating plan and capacity model

## Deployment profiles

| Profile | Required components | Preflight and boundary |
|---|---|---|
| Personal, local | Application, PostgreSQL with compatible pgvector, optional loopback model service | Confirm disk space, private bind addresses, DB persistence and local backup destination. Hosted clients need a reachable authorized endpoint |
| Private server | Same components, HTTPS entry point, identity provider and protected secrets | Check callback URI, certificate renewal, DB network isolation, restore access and outbound provider policy |
| Team pilot | Server profile plus durable off-host recovery, alerts and a named operator | Test offboarding, purge recovery, operator access, disaster recovery and team ownership rules before onboarding real teams |

Pin runtime, database, extension and model versions. Test an actual install on a blank host before publishing commands. A readiness probe checks the authoritative store and migration compatibility. Report optional provider failure as degraded search. Stop writes safely on disk exhaustion and preserve an actionable operator signal.

## Quantify before budgeting

For an illustrative pilot assume 10,000 live memories, two retained text revisions per memory, 2 KiB per revision and one 768-dimensional float32 embedding per live memory. Raw text is about 39 MiB and raw embeddings about 29 MiB. Those are payload lower bounds. Heap overhead, full-text and vector indexes, WAL, audit events, snapshots and replication add storage. During reindex include both generations. Size a real fixture, measure peak usage during migration and leave room for rollback.

Monthly cost worksheet: host plus storage plus backup retention plus network transfer plus external model use. Estimate embedding volume from new and changed records, tokens per record, retries and reindex frequency. With local inference record machine time and electricity if material. Compare cost per 1,000 captures and per 1,000 queries under the same corpus and load. Owner chooses a hard external spend cap. On cap exhaustion pause enrichment and keep lexical service available. No free-tier or fixed-cost commitment is assumed.

## Proposed service objectives

| Signal | Initial target or threshold | Operator action |
|---|---|---|
| Search latency | Pilot p95 under 1 second at 10k records and five readers on published hardware | Split DB, authorization, ranking and provider timing. Compare lexical fallback |
| Index freshness | Pilot p95 under 5 minutes during normal load | Observe oldest runnable job, pause bulk backfills and replay dead letters after repair |
| Personal recovery | Trial RPO 24 hours and RTO 4 hours | Time a clean restore from an off-host backup. Record actual loss window and elapsed time |
| Team recovery | Evaluate RPO 15 minutes and RTO 2 hours before contracting a target | Add base backups and continuous WAL archiving. Test interrupted archive delivery and key recovery |
| Access isolation | Any confirmed unauthorized disclosure blocks release | Pause affected reads/exports, revoke grants, preserve redacted event evidence and reassess scope |

Collect counts, latency distributions, queue ages, retry outcomes, backup age, disk headroom and model usage. Keep labels low-cardinality. Store sensitive audit trails separately from operational metrics. Define on-call ownership, retention, alert routing and an escalation contact for each deployed team.

## Restore, upgrade and rollback rehearsal

1. Take an encrypted off-host backup. Verify checksum and restore keys from a separately protected location. Document identity-provider and application configuration recovery.
2. Restore into an isolated instance with network egress, notifications and connector pulls disabled. Recover to the chosen point. Reapply deletion and revocation records newer than that point.
3. Validate schema versions, record/revision counts, sample citation hashes and tenant boundaries. Rebuild derived indexes and invalidate all prior cache generations.
4. Validate access with newly issued credentials. Review pending side effects before resuming jobs. Record achieved RPO/RTO and corrective actions.
5. Rehearse each upgrade on a copy of the previous supported release. Use an additive migration and a dual-reader interval. If data was written after cutover, prefer a forward repair or compatible binary rollback. Restoring an old snapshot requires reconciling those writes.

During provider outages continue keyword recall and queue bounded jobs. During database outage reject writes explicitly. A lost notification acknowledgement enters reconciliation. A bad model rollout can switch back to the previous tested index generation. Test each condition in a release rehearsal and publish the observed behavior with the version.
