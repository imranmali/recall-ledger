# Product scope

The initial user is a developer alternating between two assistants on the same codebase. The first useful answer must identify the decision, the exact source and whether it still applies. A context store that merely recalls plausible old text compounds the problem it aims to solve.

The table maps the supplied Second Brain description to proposed delivery stages. Compatibility means matching user outcomes. Import formats and tool schemas require explicit compatibility fixtures before we advertise interchangeability.

| User outcome | Stage | Evidence required |
|---|---|---|
| Capture, append, edit, inspect history, trash, undo and export personal memories from MCP, CLI and web | A | All three surfaces operate on one ID and revision chain |
| Find exact identifiers and paraphrases by project, tag, source or effective date | A–B | Offline lexical fallback and cited multilingual benchmark |
| Classify, deduplicate, flag contradictions, mark canonical/draft/deprecated, link and traverse a graph | B | Explain suggested merges and require approval for destructive changes |
| Manage projects and aliases, list recent items, generate bounded core/project context for a prompt | B | Identical authorized input produces identical text and digest |
| Deliberately share one record, attribute edits, manage members, restrict administration | C | Revocation and sharing matrix passes across every interface |
| Review due items, resolve commitments, inspect digests and optional push reminders | D | Repeated delivery jobs produce one logical reminder, including across DST changes |
| Install a desktop client or PWA and connect a browser extension, Obsidian, Notion, email, calendar, iOS shortcuts and coding-session hooks | D, incremental | Each adapter passes consent, deduplication, disconnect and restore tests |
| Run in an owner-controlled environment, back up, restore and upgrade | A–D | Restore drill per release and migration fixture from the previous version |

## Additions worth validating

These are gaps in the supplied description or opportunities to make a guarantee measurable. Upstream may already implement parts of them.

| Priority | Addition | Why it earns its cost | How to accept it |
|---|---|---|---|
| A | Per-client project and operation scopes | A coding assistant for one client project should see only that engagement | A read-only client cannot capture or export outside its grant |
| B | Retrieval receipts | A user can inspect why a stale result appeared | Show revision, source, ranking signals and index freshness on a returned result |
| B | German/English evaluation corpus | A selectable multilingual model alone tells us little about ticket recall | Publish language-pair and exact-ID results alongside the lexical baseline |
| C | Share preview with revision boundary | A formerly private draft can contain unrelated confidential history | Preview exactly which text and metadata become visible, then test as the recipient |
| D | Connector dry run, redaction and spend ceilings | Bulk capture can create expensive, irreversible disclosures | Preview a sample locally, mask selected fields and stop at a configured budget |

Avoid desktop packaging until two clients complete the first demonstration. Treat multi-team administration and always-on device recording as separate product decisions.
