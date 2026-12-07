# Recall Ledger

A proposed self-hosted memory service for people who switch between AI tools. A developer records a project decision in one client, retrieves the decision and its source in another, and can see when it was superseded.

**Status:** design only. No server, installer or deployment exists yet.

## First demonstration

Record “Use Pub/Sub for delivery retries” against a synthetic project in Codex. Ask a second MCP client in German which queue handles retries. Open its cited revision, correct the decision, then ask both the current and historical question. Repeat from an unrelated account. That account should learn nothing about the project.

## Reading order

1. [Product scope and parity map](docs/scope.md)
2. [Domain, API and behavioral specification](docs/spec.md)
3. [Architecture decisions](docs/adr/README.md)
4. [Implementation sequence and release criteria](docs/delivery.md)
5. [Questions for the owner](docs/questions.md)
6. [Attribution and reuse](docs/provenance.md)

Second Brain is the functional reference. Recall Ledger is an independent working name. The first candidate consumer is Imran's [memory-enabled conversational agent](https://github.com/imranmali/memory-enabled-conversational-agent). It can exercise the same API as an external client.
