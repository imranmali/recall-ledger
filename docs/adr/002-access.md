# ADR 002 · Scope every read and preserve audience history

**Status** Proposed.

**Context.** Sharing a note can expose its earlier drafts through history, citations, edges or search caches. Duplicating it into a team workspace makes corrections and revocation hard to reason about.

**Decision.** Move the stable ID in one transaction. Record a revision visibility boundary at each transition. Permit shared edits by the author or a shared administrator. Only allow unsharing to the author's personal workspace under a defined author/admin policy. Authorize before candidate retrieval and again at materialization. Enforce row-level policies as a second boundary with a non-bypass application role. Recheck grants on every request.

**Consequences.** Links may disappear for different viewers. A cache must include audience and authorization generation. Invalidate derived summaries on membership or visibility change. Infrastructure administrators retain operational access. End-to-end encryption would require a different search design.

**Validation and reversal.** Exercise two members, one admin and two clients across REST, MCP, history, graph, exports and scheduled jobs. A single private text or metadata disclosure blocks team release. If revision rules remain ambiguous, ship personal mode while redesigning sharing.
