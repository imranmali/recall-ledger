# Recall Ledger

Recall Ledger saves project notes locally and lets MCP clients retrieve them with a stable memory ID, source and capture timestamp.

**Available now · Local pilot.** Two stdio MCP clients can share a SQLite database on the same machine. Python 3.10+ and its standard library are enough. Capture and keyword recall require no hosting account, model, API key or network connection.

## Use it with two MCP clients

Clone this repository and use the absolute path to `recall_ledger.py` in both clients. Choose the same absolute database path, principal and project in each configuration. The directory is created on the first writable launch.

```bash
codex mcp add recall-ledger -- python3 /absolute/path/to/recall-ledger/recall_ledger.py --db /absolute/path/to/memory.sqlite3 --principal local --project atlas
```

For a second client that accepts an `mcpServers` JSON configuration, add this entry using that client's configuration file. Use `--read-only` if it only needs recall. Launch the writable client once before using the reader.

```json
{
  "mcpServers": {
    "recall-ledger": {
      "command": "python3",
      "args": ["/absolute/path/to/recall-ledger/recall_ledger.py",
               "--db", "/absolute/path/to/memory.sqlite3",
               "--principal", "local", "--project", "atlas", "--read-only"]
    }
  }
}
```

In client A, call `remember` with `content`, `source` and an `idempotency_key` such as `atlas-adr17-v1`. Reuse the key if the same capture times out. In client B, call `recall` with `query: "ADR-17"`. Compare the ID, revision and source in both results. `recall` accepts a limit from 1 to 10 and returns an empty list when nothing matches. Search matches all query terms as case-insensitive substrings and prioritizes a contiguous phrase match. Keep the database on a local disk.

The OS account and client launch configuration define the trust boundary. Principal and project settings scope tool results, while programs with access to the database file can read it directly or launch the server with different settings. This pilot is for trusted clients on a single machine. Remote authentication, semantic retrieval, and team access are future milestones.

```bash
python3 -m unittest discover -s tests -v
```

The standard-library tests exercise persistence, concurrent retry and scope. With the optional official `mcp` Python SDK installed, the suite also verifies a capture from a JSON-RPC client can be recalled by an independent SDK client. This check was run with SDK 1.29.0.

## Edit, recover and export memories

| MCP tool | How to use it |
|---|---|
| `get`, `history` | Read a memory by ID, fetch an earlier revision, or page through revision history with `before_revision`. |
| `update`, `append` | Send the ID, current `expected_revision` and new text. A stale revision must be read again before retrying. |
| `forget`, `restore` | Send the ID and current `expected_revision`. Use `list_recent` with `trashed: true` from a writable client to find the ID and revision to restore. |
| `list_recent`, `export_memories` | Page through the current project using the returned `next_before_id` as `before_id`. The export is JSON containing live records at their current revisions. |

If you already have a database from the initial pilot, start the writable client once to migrate it before starting read-only clients.

To copy current records into another project, save an `export_memories` JSON result and run:

```bash
python3 recall_ledger.py --project imported --import-page export.json
```

Import uses new local IDs and applies one page atomically. Replaying a page returns the same receipts. A changed payload for an already imported source revision is rejected. Use a SQLite snapshot to preserve exact IDs and full history.

For a **complete local backup**, use SQLite's snapshot path. The destination must be a new file in an existing directory.

```bash
python3 recall_ledger.py --db /absolute/path/to/memory.sqlite3 --backup-to /absolute/path/to/backup.sqlite3
```

Open the snapshot using a separate client configuration with `--db /absolute/path/to/backup.sqlite3 --read-only`, then compare a known ID and its history. A snapshot holds every project, prior revision and trashed record present at backup time. Protect it like the original database. Restoring an older snapshot rolls back subsequent changes, including trash actions.

## Local dashboard, CLI and effective dates

Start the capture/search dashboard bound to loopback. Open the full URL printed in your terminal. It contains a session credential. Anyone who receives it while the process runs can use the configured local scope.

```bash
python3 recall_ledger.py --project atlas --dashboard 0
python3 recall_ledger.py --project atlas --call recall '{"query":"ADR-17"}'
```

MCP, the dashboard and one-shot CLI commands share storage when the database, principal and project settings match. The dashboard provides capture and recall. Use MCP or the CLI for edits, trash, history and export.

Use `effective_on` on capture or edit and `as_of` on recall with a UTC calendar date such as `2024-02-29`. An edit cannot precede the previous revision's date. Multiple revisions on the same day resolve to the latest revision, and records in current trash stay hidden from historical search. Launch a writable client once after updating to migrate the SQLite file.

See the [reproducible benchmark and measured results](benchmarks/README.md). Local exact and historical recall passed on the synthetic holdout. The bilingual quality gate remains unmet.

## Planned product

## A decision across two tools

Suppose the Atlas project records “ADR-17 selects Pub/Sub for retry delivery” in Codex. The next day, a developer opens another MCP client and asks *Welcher Dienst übernimmt die Wiederholungen?* The intended result is the decision, its effective date and a link to the supporting revision. If Atlas later moves to another service, the old link still identifies the original decision within the reader’s current permissions.

| Step | What the developer sees | What the pilot must prove |
|---|---|---|
| Save a decision | Project, audience and source are explicit | Retrying the save creates one record |
| Ask from another client | A short result with a source revision | The source opens under this client’s grant |
| Correct the decision | The earlier version remains available in history | Current and historical questions resolve to their respective revisions |
| Switch projects | The visible project and retrieval scope change together | A private distractor in another project contributes zero snippets or counts |

The first milestone uses exact identifiers. The German paraphrase exercises the subsequent bilingual retrieval milestone. Keeping those demonstrations separate makes a weak ranking model distinguishable from a broken storage or permission boundary.

## Who it is for

- **An individual developer** who wants to resume project work across assistants while retaining control over records and exports.
- **A team member** who wants to publish one reviewed decision without disclosing the private notes that led to it.
- **An agent developer** who needs a bounded context response, deterministic references and explicit client permissions.
- **A self-hosting operator** who needs recoverable storage, measurable indexing cost and a way to disable external processing.

## Memory lifecycle

| Action | Planned behavior |
|---|---|
| Capture and organize | Store a note with project, source and author. Offer suggestions for tags, duplicates and contradictions. A human resolves consequential merges. |
| Recall | Combine literal identifier lookup, full-text search and optional semantic retrieval. Include the source revision and whether semantic search was available. |
| Correct and inspect | Append a dated update or replace a claim with an effective interval. Distinguish when a fact applied from when the system learned it. |
| Share and withdraw | Preview the version moving into team scope. Keep its stable ID and author. Re-evaluate recipients, history and derived summaries after an audience change. |
| Act and review | Track commitments, resolve due items and read project digests. Opt in to time-zone-aware reminders. |
| Export and recover | Export authorized records with versioned metadata. Recover trashed items during the configured window and rehearse restoration on an isolated host. |

## Personal and shared memory

| Actor | Personal workspace | Shared workspace |
|---|---|---|
| Author | Read and manage own records | Read team records and manage own shared records |
| Other team member | Own personal records only | Read approved shared revisions |
| Team administrator | Own personal records only | Manage membership and shared records under the team policy |
| Connected AI client | Limited by both its grant and the person’s permissions | Same rule, including on exports, graph traversal and prompt context |

Private-by-default capture, a share preview, and a visible scope selector are product requirements. Database administrators and machines running a client are part of the trust model. A recipient may retain a downloaded copy after access is withdrawn. The proposed boundaries are detailed in the [privacy and access design](docs/access-and-lifecycle.md).

## How the service will work

A Java 21 / Spring Boot application will expose REST and MCP over a common authorization layer. PostgreSQL will hold memories, revisions and indexing jobs. Committing a memory also records the work needed to index it. Lexical retrieval can serve the committed text while an optional embedding worker catches up. Before emitting any hit, the service will recheck its revision and audience.

| Surface | First use | Later work |
|---|---|---|
| MCP | Save and retrieve from two independently configured clients | History, projects, approved shared context and commitments |
| REST and CLI | Exercise the same operations with reproducible fixtures | Import/export, diagnostics and job status |
| Dashboard | Capture, search, inspect a citation, correct and restore | Sharing, audit views, connector previews and reminder settings |
| Integrations | Select one source from pilot usage | Notes, browser, calendar, mail, mobile shortcuts and opt-in session hooks |
| Deployment | Single-authority laptop or private server using Compose | Desktop packaging and a managed deployment profile after operator trials |

### Example client interaction

Illustrative MCP tool arguments for the proposed personal capture and search. Tool names and schemas will be versioned during the first implementation.

```json
{"name":"remember","arguments":{"content":"ADR-17 selects Pub/Sub for retry delivery.","source":"adr/17","idempotency_key":"atlas-adr17-v1"}}
```

```json
{"name":"recall","arguments":{"query":"ADR-17","limit":3}}
```

An example hit would identify memory `m17`, revision `1`, source `adr/17` and retrieval mode `lexical`. A query without qualifying evidence returns an empty list. Opening a citation requires authorization even when the ID is known.

## How to evaluate the project today

1. Choose ten redacted questions from real work. Include an exact identifier, an outdated decision and a question with no answer.
2. Try them against the reference product. Record the expected source and where a wrong answer costs time.
3. Review the proposed acceptance tests against those failures. Implementation is justified when an unmet need recurs or independent deployment is itself a requirement.
4. Try the local pilot above, then compare its results with the next milestones in the [delivery plan](docs/delivery.md).

## Free-tier pilot

Start on an existing laptop with lexical search and zero paid API calls. An optional hosted profile pairs a sleeping Render web service with Neon PostgreSQL. The SQLite stdio pilot runs locally today. The Compose and hosted profiles remain planned. [Deployment runbook](docs/free-tier-deployment.md) · [Release test plan](docs/free-tier-tests.md)

## Roadmap

| Gate | Demonstration required for release |
|---|---|
| A · Personal memory | Two clients can save, cite and correct a decision. Retry, wrong-project access, model outage and restore tests pass. |
| B · Retrieval quality | A held-out English/German corpus shows whether hybrid retrieval improves on the lexical baseline and preserves exact identifiers. |
| C · Team use | Shared history, exports, graph edges and caches pass an audience-isolation matrix across membership changes. |
| D · Integrations | One opt-in source passes replay, redaction and revocation tests before its contract is reused for another adapter. |

## Documentation

| If you want to… | Read |
|---|---|
| Compare reference features, priorities and proposed additions | [Scope and parity](docs/scope.md) |
| Understand the domain and the REST/MCP contract | [Behavioral specification](docs/spec.md) and [implementation blueprint](docs/blueprint.md) |
| Understand the technology choices and alternatives | [Architecture decisions](docs/adr/README.md) and [research notes](docs/research.md) |
| Review permissions, retention and trust assumptions | [Access and data lifecycle](docs/access-and-lifecycle.md) |
| Plan the dashboard, integrations and client onboarding | [Client and integration design](docs/clients.md) |
| Size, operate, upgrade and recover an installation | [Operations and capacity](docs/operations.md) |
| Plan implementation tickets and judge release readiness | [Delivery and evaluation](docs/delivery.md) and [work breakdown](docs/work-packages.md) |
| Resolve owner decisions and review third-party rights | [Owner questions](docs/questions.md) and [provenance](docs/provenance.md) |

## Reference and licensing

Rahil Pirani’s Second Brain is the functional reference. Recall Ledger’s documents are independently written. Its public planning repository has no outgoing open-source license selected. Any future reuse of upstream code or assets needs an inventory of the exact material and applicable terms. [Reference project](https://github.com/rahilp/second-brain-cloudflare) · [Reuse policy](docs/provenance.md)
