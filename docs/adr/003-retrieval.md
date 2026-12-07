# ADR 003 · Hybrid recall with an observable fallback

**Status** Proposed.

**Context.** Exact issue keys, German compounds and paraphrases fail in different ways. A mandatory LLM on the synchronous write path also makes saving depend on provider availability.

**Decision.** Persist text and enqueue embeddings atomically. Merge authorized lexical and vector candidate lists by reciprocal rank, deduplicate on memory ID and break ties on ID. Keep a literal identifier lookup alongside normalized text. Filter validity and audience before ranking. Include source revision, retrieval mode and model version in the receipt. Default the pilot to local inference. Keep classification advisory.

**Consequences.** Fallback remains usable during outages. Changing model or dimension needs a versioned reindex. Build a shadow index, compare against a frozen corpus, then switch the active version with a rollback pointer.

**Validation and reversal.** Compare lexical, vector-only and hybrid rankings on exact, paraphrase and cross-language queries. Keep lexical as default if hybrid misses its release gate. Require a fresh evaluation for a new model, fusion rule or embedding provider.
