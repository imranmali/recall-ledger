# ADR 001 · One portable deployment

**Status** Proposed.

**Context.** A personal pilot needs a straightforward restore path. A Cloudflare Worker with D1/Vectorize matches the reference deployment and reduces server operations. A local SQLite service has low setup cost but adds a second storage path if the team edition later uses PostgreSQL.

**Decision.** Start with Java 21, Spring Boot, PostgreSQL full-text search and pgvector in Docker Compose. Serve REST and MCP from one application. Use a PostgreSQL outbox in the same transaction as the record change. Run index jobs in-process with leases, retry limits and revision checks.

**Consequences.** One backup contains primary data and job state. The operator owns upgrades, TLS, backups and disk usage. Desktop-only use while the host is offline and Cloudflare one-click deployment are deferred. Keep a local embedding endpoint optional.

**Validation and reversal.** Restore to a clean machine and run a two-client capture/read. Measure idle RAM and hosting cost against the owner's budget. Reopen this decision if the pilot requires Cloudflare-native deployment or installation without Docker.
