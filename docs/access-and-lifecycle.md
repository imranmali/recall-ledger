# Access, privacy and the life of a record

## Trust boundaries

The owner controls the application, database, backup destination and model endpoint. A team administrator is an application role. A host or database administrator is privileged infrastructure personnel. Clients can retain what they receive. Offer a local inference profile and require a recorded choice of provider, allowed projects and fields before sending text to a remote endpoint. Review where backups, support exports and monitoring data go on their own terms.

| Scenario | Design control | Release evidence |
|---|---|---|
| Client asks for a different project or old source ID | Enforce grant intersection on every endpoint including historical reads, counts and export | Two users and two clients run the same fixture with disjoint grants |
| Pooled connection retains prior identity | Transaction-local settings, default deny on missing context, non-owner service role | Alternate requests from both principals on one pooled connection |
| Search result or cached summary survives an unshare | Check live authorization, source revision and publication boundary at delivery | Warm each cache, unshare, then repeat all reads |
| Model interprets a stored instruction as authority | Return quoted source data, isolate trusted context slots, require explicit user publication and authorization for side effects | A fixture containing recorded instructions cannot grant a tool permission or publish a policy slot |
| Import contains private history or a credential | Preview selected fields, redact obvious secrets, allow cancellation and restrict source scope | Synthetic fixture leaves sensitive fields out of text, logs, vectors and summaries |
| Client token or connector consent is withdrawn | Validate resource audience, expiry and grant generation. Separate MCP and upstream provider credentials | Revoke while a job is queued. Recheck access before ingest and before delivery |
| Export crosses audience or redirects to an unsafe source | Manifest scoped to requester, expiring delivery reference, approved URL schemes and explicit outbound fetch policy | Cross-user export and untrusted source fixtures produce no unauthorized bytes |
| Application backup restores a deleted memory | Independently retained deletion markers and a restore gate before traffic | Restore an older snapshot, reapply markers and prove absence from search, history and notifications |

## Data inventory and deletion

| Data | Collection and purpose | Proposed handling and unresolved choice |
|---|---|---|
| Memory text, source and history | Explicit capture or opted-in source, used for retrieval and evidence | Trash hides content immediately. Owner sets recoverable window. Purge removes text, history and derivatives |
| Embeddings, summaries and links | Derived from authorized source records | Treat as sensitive. Record dependencies, invalidate on change and rebuild only from live records |
| Grant, membership and provider credentials | Access enforcement and sync | Encrypt provider secrets with separately managed keys, rotate and revoke by connector. Exclude credentials from portable exports |
| Audit and diagnostics | Establish who performed a high-impact operation and whether jobs succeeded | Log opaque IDs and event type. Avoid prompts, tokens, query text and content-bearing URLs. Set retention and restrict log access |
| Backups and markers | Disaster recovery | Encrypt backups, restrict restore access, document expiry. Retain suppression markers at least through the oldest restorable backup |
| Notifications and exports | User-directed delivery | Default lock-screen text to a generic reminder. Allow explicit export, document downstream custody and expire download references |

## Team lifecycle

Invitation binds an intended identity, role and expiry. Accepting creates a membership with a fresh generation. Sharing previews the current revision, source metadata, tags and recipient scope. A transaction moves the stable ID and establishes its shared history boundary. Preserve previous private history only for its original authorized audience. A later withdrawal immediately excludes the item from team searches, counts, digests and pending deliveries.

On offboarding, revoke sessions/grants for the team, cancel or reassign queued team work and keep approved shared revisions with attribution. Hold transfer/unshare decisions behind the owner policy. Personal export and erasure require verifying identity and separating personal material from authored shared records. Record any retention exception and who approved it before implementing an automated purge.

## Deployment-specific privacy review

Before a team pilot, identify the operator and data controller, purposes, recipients, retention periods, processing locations, provider agreements and who responds to access or erasure requests. Determine applicable lawful bases with the deployment owner, especially before importing employee mail or calendars. Assess whether a data protection impact assessment is required in that context. Record a decision on each external processor. Self-hosting and passing engineering tests alone cannot establish legal compliance. [European Commission guidance](https://commission.europa.eu/law/law-topic/data-protection/information-business-and-organisations/principles-gdpr_en)
