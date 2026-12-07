# Client onboarding, dashboard and connectors

## Compatibility contract

Ship against a named MCP specification revision and record each tested client, version, OS, transport, identity provider, callback type and test date. Target Codex plus a second independently configured client. Confirm the actual supported authentication and transport in a spike before selecting the second client. Keep unsupported versions marked unverified. Local-only hosts and remotely hosted clients need different network reachability.

| Journey | Happy path | Failure experience |
|---|---|---|
| Connect a client | Discover protected resource and issuer, consent to project/read scope, list tools and open a cited revision | Distinguish wrong audience, expired consent, unreachable host and missing scope. Offer reconnect with requested scope |
| Capture | Show personal workspace by default, select project, enter source, save and open receipt | Preserve input after a timeout and retry the same key |
| Recall | Filter by project, effective date and source, inspect excerpt and citation | Distinguish no matches, degraded lexical mode and unavailable service. Never hint at hidden hits |
| Correct or share | Compare revisions, confirm audience and preview exactly what becomes visible | On stale revision, show the latest authorized version and require review before resubmission |
| Trash or import | Show recovery window or preview counts and redactions | Give actionable errors per visible row and a cancellation path |
| Operate a connector | See granted scope, last successful sync, lag and pause/disconnect controls | Explain expired consent, paused budget, backoff and isolated invalid items |

Use keyboard-operable controls, meaningful names, visible focus, an announced save/search status and a non-graph list for relationships. Keep timestamps machine-readable and present local time and zone. Test English and German layouts, long project names, empty states, mobile zoom, high contrast and screen-reader announcements. Record results for each core journey.

## Capture adapters

| Adapter family | Initial boundary | Hard case for acceptance |
|---|---|---|
| Manual API, MCP, dashboard, CLI | One explicit save | Timeout/retry yields one logical record |
| Notes and browser | User-selected document or excerpt | Renames, edits and repeated imports retain source identity |
| Calendar and reminders | Opted-in calendars and minimal event fields | Recurrence exceptions, timezone changes, DST gaps and cancelled events |
| Email | Selected folder or label, field preview, explicit body inclusion | Quoted threads, revoked consent and attachments with unrelated personal data |
| Coding session hooks | User-selected session summary and project | Omit environment values and private tool output. Allow review and discard |
| Mobile and desktop | Explicit share action before background capture | Interrupted transfer, duplicate delivery and local cache removal on sign-out |

Every adapter declares supported fields, operation scopes, stable upstream key, deletion behavior, retry model and cursor semantics. Deduplicate by connector instance, source ID and upstream version. Commit a page’s mutations before moving its cursor. Treat cursor expiry as a scoped rescan with the same keys. Keep an explicit conflict when a user-edited memory and its upstream source diverge. Disconnect halts future pulls and offers a separate reviewed choice for prior captures. Require conformance evidence for one adapter before starting the next.

## Reminder contract

Store a local schedule, IANA timezone, next UTC instant and a unique occurrence ID. Ask the owner to choose DST gap and overlap rules. Persist a delivery claim, observe provider acknowledgement, then advance. An ambiguous external acknowledgement may cause duplicate transport delivery. Use downstream idempotency where available, suppress duplicate logical entries and document the residual risk. Recheck the recipient, visibility and due status immediately before dispatch.
