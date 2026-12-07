# Delivery plan and release gates

Sequence assumes one developer and access to two real MCP clients. Gates describe proposed targets, not measured results. Set hardware and monthly budget before estimating calendar dates.

| Stage | Work in dependency order | Exit evidence |
|---|---|---|
| A · Personal vertical slice | Define fixtures and grant model → PostgreSQL migrations → authenticated REST capture/read/update → lexical search → MCP tools and client authentication → minimal dashboard, CLI, trash and export | Run the capture/correct/recall story in two independently configured clients. Restore an export to a blank deployment and compare record IDs, revision chains and tags. Denied operations reveal no record content |
| B · Recall quality | Label bilingual corpus → measure lexical baseline → versioned embedding jobs → hybrid ranking → history, links, classification, projects and prompt projections | Publish baseline and candidate results with dataset version, model, hardware and latency. Verify historical corrections and reproducible context bytes |
| C · First team | Membership and client scopes → share preview and revision boundary → administrative UI → revoke, audit and offboard | Test the full authorization matrix with two users and one admin. Include stale caches, graph counts, digests, exports, trash and pending jobs. Zero unauthorized results |
| D · Integrations and operations | Pilot one opt-in adapter → repeatable adapter conformance suite → reminders and digests → remaining adapters, desktop and PWA | Replay an import without duplicates, revoke access mid-sync, recover interrupted delivery and restore a previous-version backup |

## Evaluation protocol

Freeze a synthetic corpus of 1,000 memories across two projects and three principals. Label 80 questions before tuning, with 20 each for exact identifiers, same-language paraphrases, cross-language questions and historical/superseded decisions. Include English-to-German and German-to-English cases. Add 20 separate unanswerable questions and private distractors. Keep a held-out half stratified by category. Record expected source revision and acceptable alternatives.

Proposed pilot gate: exact ID top-1 at least 95%, relevant citation in top five on at least 80% of bilingual queries, and zero unauthorized citations. Report counts alongside percentages because slices are small. Hybrid must beat lexical on held-out cross-language recall without reducing exact-ID top-1. Measure p95 search time at 10,000 memories and five concurrent readers on a named machine. Start with a one-second target and report cold and warm results separately. Capture the provider calls and cost per thousand writes. A missed quality gate sends the team back to ranking or corpus design before adding connectors.

## First implementation issue

Deliver only authenticated personal capture and recall across two clients. Fixture: in project Atlas, save “ADR-17 selected Pub/Sub.” Retrieve ADR-17 in the second client and open its source revision. Replay the capture key and verify one row. Try from a different principal and verify an empty result. Run once with the model endpoint down. Attach a transcript using synthetic content and a passing integration test. Follow with correction/history, restore, then the bilingual benchmark.
