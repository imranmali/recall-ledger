# Free-tier test and release plan

**Status:** release criteria for the planned Compose and hosted profiles. The local SQLite pilot passed seven integration tests covering two MCP client implementations, persistence, scoped access, concurrent retries, revision and trash history, paged export, migration and backup recovery. Hosted smoke and effective-date recall tests remain pending. Run destructive and quota-failure cases locally with synthetic fixtures. Use a small hosted smoke test to confirm provider-specific behavior. Capture the release SHA, image digest, client versions, configuration profile and date for every run.

## Fixture and sequence

Create two principals, two projects, a read-only client and a writable client. Seed 100 short decisions with exact issue keys, one superseded decision and private decoys. Use deterministic timestamps and expected revision IDs. Keep a clean export and manifest with counts and hashes. No paid provider credentials are required.

| ID | Where and when | Procedure | Acceptance |
|---|---|---|---|
| F1 | Local, every change | Bootstrap a blank DB, migrate, start with enrichment disabled | Ready endpoint succeeds. A missing DB yields an explicit unavailable status |
| F2 | Local and hosted, release | Capture ADR-17 in client A and search in B. Retry the same write key after a simulated lost response | One record and one revision. Both clients resolve the identical citation |
| F3 | Local and hosted, release | Search and open a known private ID using the other principal. Attempt mutation with a read-only grant | No private content, title or count. Denied mutation leaves the revision unchanged |
| F4 | Local, every change | Correct the decision, query before/after its effective date and issue simultaneous stale edits | Correct cited revision for each date. Only one competing edit succeeds |
| F5 | Local, every change | Disable model endpoint and deny model egress during capture and search | Exact lookup works, receipt identifies lexical mode, external model requests total zero |
| F6 | Hosted, release | Let the service sleep naturally. Measure first request, retry a timed-out capture, then make ten warm reads | Recovery succeeds within the tested client retry window, with no duplicate. Report cold and warm latency separately |
| F7 | Local, release | Simulate unavailable DB and exhausted write budget. Restart application during queued work | No false acknowledgement. Recovery preserves committed IDs, retries are bounded and no paid fallback starts |
| F8 | Both, release | Restart or redeploy the app. Export to operator disk and restore into a clean local instance | Counts, IDs, revision links and sampled hashes match. Credentials stay out of the export |
| F9 | Local, release | Rehearse upgrade from previous supported release and rollback with a post-upgrade write | Previous compatible binary reads it, or the documented reconciliation procedure preserves it |
| F10 | Hosted, each pilot | Record service hours, build minutes, DB CU-hours, storage and transfer before and after the session. Recheck after dashboards settle | Projected monthly use fits remaining allowances and observed charges are zero. Unavailable usage evidence leaves the gate pending |

## Execution budget

Run unit, API contract and database integration tests on the developer machine. Test search at 10,000 synthetic records locally as a separate performance run. Reserve hosted builds for release candidates. Limit a hosted smoke run to two principals, 100 fixture records and five concurrent readers. Stop immediately on unexpected spend, private data disclosure or repeated startup failure. Never consume a real monthly quota to demonstrate its exhaustion.

## Release record

For each case record pass, fail or pending, observed outcome, duration and a redacted evidence link. Attach warm/cold timings, peak memory, API call counts, export manifest and provider usage readings. Keep real tokens and connection strings out of logs. The implementer owns local checks and the pilot operator signs off on hosted usage and recovery. Publish the local profile once its required tests pass. Advertise the hosted profile only after its own smoke, cost and restore checks pass. Track initial-release upgrade coverage as pending until a prior release fixture exists.
