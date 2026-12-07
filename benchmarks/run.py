"""Reproduce the free local retrieval benchmark against an isolated SQLite database."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import platform
import sqlite3
import statistics
import sys
import tempfile
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recall_ledger import Ledger

# Each row provides a topic, two source-language records and independent paraphrases.
TOPICS = [
    ("retry", "Retry delivery uses an exponential backoff policy.", "Fehlgeschlagene Zustellungen werden mit wachsender Wartezeit wiederholt.", "How do we space repeated delivery attempts?", "Wie wächst die Pause zwischen Zustellversuchen?"),
    ("database", "PostgreSQL is the authoritative primary store.", "PostgreSQL ist die maßgebliche Datenbank.", "Where is the source of truth persisted?", "Wo liegt der verbindliche Datenbestand?"),
    ("cache", "The dashboard invalidates cached summaries after a visibility change.", "Nach einer Freigabeänderung werden zwischengespeicherte Zusammenfassungen verworfen.", "What clears saved overviews when the audience changes?", "Was passiert mit alten Übersichten nach dem Teilen?"),
    ("hosting", "The pilot runs on a laptop with no hosting account.", "Der Probelauf startet auf einem Notebook ohne Hostingkonto.", "Where can I start without a cloud subscription?", "Kann ich den Versuch lokal starten?"),
    ("backup", "Encrypted database snapshots are copied to a separate drive.", "Verschlüsselte Datenbanksicherungen liegen auf einem separaten Laufwerk.", "Where do we keep protected recovery copies?", "Wohin legen wir geschützte Wiederherstellungskopien?"),
    ("identity", "The identity provider issues short-lived access grants.", "Der Identitätsanbieter stellt kurzzeitig gültige Zugriffsberechtigungen aus.", "What gives out temporary access permissions?", "Wer vergibt zeitlich beschränkte Rechte?"),
    ("queue", "Pub/Sub handles asynchronous delivery for the first release.", "Pub/Sub übernimmt die asynchrone Zustellung der ersten Version.", "Which message bus dispatches work in the background?", "Welcher Dienst transportiert Aufträge im Hintergrund?"),
    ("quota", "Bulk indexing pauses once the workspace reaches its spending limit.", "Die Massenindexierung stoppt am Ausgabenlimit des Arbeitsbereichs.", "When do we stop processing the backlog for cost reasons?", "Ab wann unterbrechen wir die Verarbeitung aus Kostengründen?"),
    ("reminder", "Commitment alerts use the recipient's selected time zone.", "Erinnerungen richten sich nach der gewählten Zeitzone des Empfängers.", "Whose clock decides when a task notification arrives?", "Welche Ortszeit gilt für eine Aufgabenmeldung?"),
    ("retention", "Trashed records remain recoverable for thirty days.", "Gelöschte Einträge lassen sich dreißig Tage lang wiederherstellen.", "How long can I undo removal of an item?", "Wie lange kann ich das Entfernen rückgängig machen?"),
]


def seed(path, count):
    workspaces = [Ledger(path, "owner", "atlas", False),
                  Ledger(path, "owner", "other", False),
                  Ledger(path, "visitor", "atlas", False)]
    owner, other, visitor = workspaces
    expected, cases = {}, []

    def add_case(category, split, query, record=None, as_of=None):
        cases.append({"category": category, "split": split, "query": query,
                      "expected": None if record is None else [record["id"], record["revision"]],
                      "as_of": as_of})

    for index, (topic, en, de, en_question, de_question) in enumerate(TOPICS):
        split = "calibration" if index % 2 == 0 else "heldout"
        for direction, content, own_question, translated_question in (
            ("en", en, en_question, de_question), ("de", de, de_question, en_question),
        ):
            number = 2 * index + (1 if direction == "en" else 2)
            marker = f"ADR-{number}"
            record = owner.remember(f"{marker} {content}", f"{topic}-{direction}", marker, "2024-01-01")
            expected[marker] = record["id"]
            add_case("exact", split, marker, record)
            add_case(f"paraphrase-{direction}", split, own_question, record)
            add_case(f"cross-language-{direction}", split, translated_question, record)
            historical_marker = f"HIST-{number}"
            historical = owner.remember(f"{historical_marker} {content}", "history", historical_marker, "2024-01-01")
            owner.update(historical["id"], 1, f"{historical_marker} Decision superseded.", "2024-03-01")
            add_case("historical", split, historical_marker, historical, "2024-02-01")
            # A matching decoy under both an unrelated project and principal.
            for workspace in (other, visitor):
                workspace.remember(f"{marker} {content}", "private-decoy", marker, "2024-01-01")
            query = f"withheld-{number}"
            visitor.remember(query, "private-decoy", query)
            add_case("unanswerable", split, query)
    for i in range(count - 100):
        workspace = owner if count == 10000 else workspaces[i % len(workspaces)]
        marker = f"ADR-{1000 + i}"
        receipt = workspace.remember(f"{marker} Synthetic workload record {i}.", "load", marker)
        if workspace is owner:
            expected[marker] = receipt["id"]
    return owner, cases, sorted(expected)


def evaluate(owner, cases):
    rows = []
    for case in cases:
        result = owner.recall(case["query"], limit=5, as_of=case["as_of"])
        checked = [[row["id"], row["revision"]] for row in result["matches"]]
        rows.append(dict(case, ranked=checked,
                         unauthorized=sum(row["source"] == "private-decoy" for row in result["matches"])))
    return rows


def performance(owner, queries):
    # First query after a fresh sqlite connection. The OS page cache is not cleared.
    started = perf_counter()
    owner.recall(queries[0])
    first_ms = (perf_counter() - started) * 1000

    def timed(query):
        started = perf_counter()
        owner.recall(query)
        return (perf_counter() - started) * 1000

    with ThreadPoolExecutor(max_workers=5) as pool:
        timings = sorted(pool.map(timed, (queries[i % len(queries)] for i in range(250))))
    return {"first_query_ms": round(first_ms, 3), "warm_p50_ms": round(statistics.median(timings), 3),
            "warm_p95_ms": round(timings[237], 3), "readers": 5, "samples": len(timings)}


def interval(wins, total):
    """Descriptive Wilson interval. Fixture questions are not independently sampled."""
    z = 1.96
    proportion = wins / total
    scale = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / scale
    radius = z * math.sqrt((proportion * (1 - proportion) + z * z / (4 * total)) / total) / scale
    return [round(max(0, center - radius), 4), round(min(1, center + radius), 4)]


def processor_name():
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.processor() or platform.machine()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save raw synthetic ranks and metrics as JSON.")
    parser.add_argument("--require-gates", action="store_true", help="Exit nonzero if any quality gate fails.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        owner, cases, _ = seed(root / "quality.sqlite3", 1000)
        rows = evaluate(owner, cases)
        load, _, queries = seed(root / "load.sqlite3", 10000)
        metrics = performance(load, queries)
    summary = {}
    for case in rows:
        key = f'{case["split"]}/{case["category"]}'
        bucket = summary.setdefault(key, {"total": 0, "top1": 0, "top5": 0})
        bucket["total"] += 1
        ranked, expected = case["ranked"], case["expected"]
        bucket["top1"] += ranked[:1] == [expected] if expected else not ranked
        bucket["top5"] += expected in ranked if expected else not ranked
    unauthorized = sum(case["unauthorized"] for case in rows)
    cross = [value for key, value in summary.items() if key.startswith("heldout/cross-language-")]
    exact = summary["heldout/exact"]
    cross_hits, cross_total = sum(v["top5"] for v in cross), sum(v["total"] for v in cross)
    intervals = {"exact_top1": interval(exact["top1"], exact["total"]),
                 "cross_language_top5": interval(cross_hits, cross_total)}
    gates = {"exact_top1_at_least_95_percent": exact["top1"] / exact["total"] >= .95,
             "bilingual_top5_at_least_80_percent": cross_hits / cross_total >= .8,
             "zero_unauthorized_results": unauthorized == 0, "p95_under_one_second": metrics["warm_p95_ms"] < 1000}
    report = {"fixture_version": 1, "mode": "lexical", "quality_records": 1000, "load_records": 10000,
              "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
              "platform": platform.platform(), "processor": processor_name(), "visible_cpus": os.cpu_count(), "network_model_calls": 0,
              "counts": summary, "latency": metrics, "gates": gates, "descriptive_wilson_95": intervals,
              "unauthorized_results": unauthorized}
    print(json.dumps(report, indent=2))
    if args.output:
        args.output.write_text(json.dumps(dict(report, rankings=rows), indent=2, ensure_ascii=False) + "\n")
    if args.require_gates and not all(gates.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
