# Free-tier deployment plan

**Status:** the [SQLite stdio pilot](../README.md#use-it-with-two-mcp-clients) runs locally today. The Compose and hosted profiles below remain planned. Provision those profiles after a tagged image, migrations, authentication configuration and export tooling exist. The goal is a pilot with zero provider charges. Use synthetic records until recovery and access tests pass.

| Profile | Choose it when | Trade-off |
|---|---|---|
| Existing laptop with Compose | Both clients can reach the host and you can keep a local backup | No hosting account or model API key. Owner supplies hardware, electricity and uptime |
| Render Free web service + Neon Free PostgreSQL | A remote client needs an HTTPS endpoint for occasional sessions | Cold starts, compute suspension and finite storage. Scheduled reminders and continuous background jobs cannot depend on a sleeping web process |

## Local deployment rehearsal

1. Pin the release and image digest. Verify compatible PostgreSQL and extension versions. Start one application container and one database with a persistent volume. Bind the application to loopback for local clients. Keep the database private.
2. Run migrations with a separate migration account. Supply a limited runtime DB credential and configure an issuer, client grant and callback supported by the two chosen clients. For an offline pilot include a local identity provider or use a separately validated local-client auth profile.
3. Enable literal and full-text search. Disable external embeddings, summarization, connector sync and push. Confirm readiness, capture a synthetic decision and retrieve its revision from both clients.
4. Restart both containers with their volumes, repeat the read, then restore an encrypted export to a separate local database. Record results in the [test plan](free-tier-tests.md).

## Hosted deployment rehearsal

1. Check both provider dashboards for the Free plan, remaining allowances and overage behavior. Use a workspace with no paid services or billable overages enabled. If a hard zero-spend path cannot be confirmed, use the local profile.
2. Create one Neon Free project. Choose a suitable region near the web service. Require TLS, separate the migration role from the non-owner application role, and keep connection details in service secrets. Start with one small connection pool. Check extension compatibility before enabling vector features.
3. Create one Render Free web service for the pinned application image. Bind to the platform port on all container interfaces. Put durable state in PostgreSQL. Configure the public HTTPS origin, trusted issuer, token audience and exact callback URLs. Verify the chosen identity provider also fits the zero-spend budget.
4. Run migrations once with the migration account from a trusted operator machine. Start the service with only runtime credentials. Set JVM memory limits after measuring resident memory on the actual instance. Leave headroom for native allocations. Capture startup duration and peak memory before admitting clients.
5. Run the hosted smoke suite once warm and once after natural inactivity. Avoid keepalive pings, constant DB health polling and periodic rebuilds. Show a retryable cold-start message and reuse capture keys after timeouts.
6. Record starting and ending provider usage. Export an encrypted owner copy to an existing local disk, verify restore, then remove test records. To retire the pilot, disconnect clients, revoke credentials and retain the verified export before the owner removes resources.

## Budget and fallback

Snapshot checked 7 December 2026. Render lists 750 free instance-hours per workspace per calendar month. Builds and outbound bandwidth also consume workspace allowances. Neon lists 100 CU-hours monthly, 1 GB database storage and 5 GB monthly network transfer per Free project. Recheck the dashboards before each deployment. [Render limits](https://render.com/docs/free) · [Neon pricing](https://neon.com/pricing)

At 0.25 CU for four active hours per day over 30 days, estimated database use is 30 CU-hours. Polling that keeps the same compute awake continuously would use about 180 CU-hours. Measure actual usage including wake tails, imports and retries. At 70% of any allowance, inspect growth and take a fresh export. At 85%, pause bulk imports and test runs. If the projected month exceeds quota, switch to the restored local copy before suspension. These are proposed operator thresholds. A quota interruption must never trigger automatic billing or a successful response for an uncommitted write.

For rollback, redeploy the previous compatible image against the additive schema. If it cannot read new writes, stop writes, export, reconcile and restore locally. Record the last durable revision before switching clients to the replacement authority.
