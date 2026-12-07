# Local retrieval benchmark

Run from the repository root with Python's standard library.

```bash
python benchmarks/run.py --output benchmark.json
python benchmarks/run.py --require-gates
```

The second command exits nonzero when a release target is missed. The benchmark uses temporary databases and synthetic records. [Recorded raw rankings and metrics](lexical-baseline.json).

| Held-out or load measurement | Observed | Gate |
|---|---|---|
| Exact identifier top-1 | 10/10 | Pass on this fixture, target ≥95% |
| Historical revision top-1 | 10/10 | Correct revision on every historical holdout |
| Cross-language top-5 | 0/10, 0/5 in each direction | Fail, target ≥80% |
| Same-language paraphrase top-5 | 0/10 | Lexical baseline |
| Unauthorized results | 0 across 100 probes | Pass on this fixture |
| Warm p95 | 19.7 ms across 250 queries, five concurrent readers | Pass, target <1 s |
| External model calls | 0 | No model spend |

The quality corpus has 1,000 records across three principal/project scopes. Questions derive from ten paired topics. Five topics are held out in both directions. The load corpus has 10,000 records, with most searchable in the measured principal and project. The run identifies its CPU, Python and SQLite versions in JSON. The first-query measurement opens a fresh connection with the OS cache intact. These are storage-service timings from the local process and exclude MCP framing and network delay.

The descriptive Wilson 95% interval for exact matches is 72.25–100%. The corresponding interval for cross-language matches is 0–27.75%. Queries share topics, so these intervals do not establish population-level confidence. The recorded IDs are generated per run. Compare ranked relevance and aggregate counts across runs.

The checked-in local build stays on lexical search. Semantic or bilingual release claims require a candidate compared against this baseline and a larger, independently labeled set.
