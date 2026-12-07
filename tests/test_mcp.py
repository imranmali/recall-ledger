import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SERVER = Path(__file__).resolve().parents[1] / "recall_ledger.py"
CAPTURE = {"content": "ADR-17 selects Pub/Sub for retries.",
           "source": "docs/adr/17", "idempotency_key": "adr-17-v1"}


class RecallIntegrationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "memory.sqlite3"

    def command(self, *flags):
        return [sys.executable, str(SERVER), "--db", str(self.db), *flags]

    @contextmanager
    def client(self, name, *flags):
        with subprocess.Popen(self.command(*flags), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8") as process:
            sequence = 0

            def request(method, params=None, notification=False):
                nonlocal sequence
                sequence += 1
                message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
                if not notification:
                    message["id"] = sequence
                process.stdin.write(json.dumps(message) + "\n")
                process.stdin.flush()
                if not notification:
                    reply = json.loads(process.stdout.readline())
                    self.assertEqual(reply["id"], sequence)
                    return reply

            try:
                reply = request("initialize", {"protocolVersion": "2025-11-25",
                                                "capabilities": {}, "clientInfo":
                                                {"name": name, "version": "1"}})
                self.assertEqual(reply["result"]["protocolVersion"], "2025-11-25")
                request("notifications/initialized", notification=True)
                yield request
            finally:
                process.stdin.close()
                process.wait(timeout=10)

    def call(self, client, tool, args, fails=False):
        result = client("tools/call", {"name": tool, "arguments": args})["result"]
        self.assertEqual(result["isError"], fails, result)
        return json.loads(result["content"][0]["text"])

    def test_persistent_capture_and_scope(self):
        with self.client("writer", "--project", "atlas") as writer:
            self.assertIn("remember", [tool["name"] for tool in writer("tools/list")["result"]["tools"]])
            saved = self.call(writer, "remember", CAPTURE)
            self.assertEqual(self.call(writer, "remember", CAPTURE), saved)
            self.call(writer, "remember", dict(CAPTURE, content="another note"), fails=True)
        with self.client("reader", "--project", "atlas", "--read-only") as reader:
            matches = self.call(reader, "recall", {"query": "adr-17"})["matches"]
            self.assertEqual(len(matches), 1)
            for key in ("id", "revision", "source", "captured_at"):
                self.assertEqual(matches[0][key], saved[key])
            self.call(reader, "remember", CAPTURE, fails=True)
            self.call(reader, "recall", {"query": "adr-17", "limit": True}, fails=True)
            self.assertEqual(self.call(reader, "recall", {"query": "missing"})["matches"], [])
        for flags in (("--project", "other"), ("--project", "atlas", "--principal", "other")):
            with self.client("unrelated", *flags, "--read-only") as client:
                self.assertEqual(self.call(client, "recall", {"query": "ADR-17"})["matches"], [])

    def test_concurrent_retry_creates_one_record(self):
        with self.client("first") as first, self.client("second") as second:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda client: self.call(client, "remember", CAPTURE),
                                        [first, second]))
            self.assertEqual(results[0], results[1])
            self.assertEqual(len(self.call(second, "recall", {"query": "Pub/Sub"})["matches"]), 1)

    def test_revision_and_trash_lifecycle(self):
        with self.client("writer") as writer, self.client("reader", "--read-only") as reader:
            saved = self.call(writer, "remember", CAPTURE)
            target = {"id": saved["id"]}
            self.call(writer, "update", dict(target, expected_revision=1, content="ADR-18 supersedes ADR-17."))
            self.call(writer, "append", dict(target, expected_revision=1, content="stale"), fails=True)
            self.call(writer, "append", dict(target, expected_revision=2, content="Keep the original queue for drains."))
            self.assertEqual(self.call(writer, "remember", CAPTURE), saved)
            latest, = self.call(reader, "recall", {"query": "drains"})["matches"]
            self.assertEqual(latest["revision"], 3)
            original = self.call(reader, "get", dict(target, revision=1))
            self.assertEqual(original["content"], CAPTURE["content"])
            page = self.call(reader, "history", dict(target, limit=1))
            self.assertEqual(page["next_before_revision"], 3)
            rest = self.call(reader, "history", dict(target, before_revision=3))["revisions"]
            self.assertEqual([row["revision"] for row in rest], [2, 1])

            self.call(reader, "forget", dict(target, expected_revision=3), fails=True)
            self.call(writer, "forget", dict(target, expected_revision=3))
            self.assertEqual(self.call(reader, "recall", {"query": "ADR-18"})["matches"], [])
            self.assertEqual(self.call(reader, "export_memories", {})["memories"], [])
            self.call(reader, "get", dict(target, revision=1), fails=True)
            self.call(reader, "history", target, fails=True)
            self.call(reader, "list_recent", {"trashed": True}, fails=True)
            trash, = self.call(writer, "list_recent", {"trashed": True})["memories"]
            self.assertEqual(trash["revision"], 4)
            self.assertNotIn("content", trash)
            self.call(writer, "restore", dict(target, expected_revision=3), fails=True)
            self.call(writer, "restore", dict(target, expected_revision=4))
            self.assertEqual(self.call(reader, "get", target)["revision"], 5)

    def test_paged_export_and_scope(self):
        with self.client("writer") as writer:
            first = self.call(writer, "remember", CAPTURE)
            self.call(writer, "remember", dict(CAPTURE, idempotency_key="second"))
            first_page = self.call(writer, "export_memories", {"limit": 1})
            second_page = self.call(writer, "export_memories",
                                    {"before_id": first_page["next_before_id"], "limit": 1})
            self.assertEqual(first_page["format_version"], 1)
            self.assertEqual(second_page["memories"][0]["id"], first["id"])
            self.assertIsNone(second_page["next_before_id"])
        with self.client("unrelated", "--project", "elsewhere") as other:
            self.assertEqual(self.call(other, "export_memories", {})["memories"], [])
            self.call(other, "get", {"id": first["id"]}, fails=True)
            self.call(other, "forget", {"id": first["id"], "expected_revision": 1}, fails=True)
            self.call(other, "export_memories", {"before_id": first["id"]}, fails=True)

    def test_upgrade_preserves_existing_memories(self):
        from recall_ledger import SCHEMA

        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute(SCHEMA)
            db.execute("INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                "existing-id", "local", "personal", CAPTURE["content"], CAPTURE["source"],
                CAPTURE["content"].casefold(), "2026-01-01T12:00:00+00:00", CAPTURE["idempotency_key"],
            ))
        for name in ("migration", "restart"):
            with self.client(name) as writer:
                self.assertEqual(self.call(writer, "remember", CAPTURE)["id"], "existing-id")
                history = self.call(writer, "history", {"id": "existing-id"})["revisions"]
                self.assertEqual([(row["revision"], row["operation"]) for row in history], [(1, "remember")])

    def test_backup_restores_revisions_without_overwriting(self):
        with self.client("writer") as writer:
            saved = self.call(writer, "remember", CAPTURE)
            self.call(writer, "append", {"id": saved["id"], "expected_revision": 1,
                                         "content": "Keep the old queue for drains."})
            backup = self.db.with_name("backup.sqlite3")
            command = [*self.command(), "--backup-to", str(backup)]
            subprocess.run(command, check=True, capture_output=True, timeout=10)
            before = backup.read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True, timeout=10).returncode, 0)
            self.assertEqual(backup.read_bytes(), before)
            self.call(writer, "forget", {"id": saved["id"], "expected_revision": 2})
        self.db = backup
        with self.client("restored", "--read-only") as reader:
            revisions = self.call(reader, "history", {"id": saved["id"]})["revisions"]
            self.assertEqual([row["revision"] for row in revisions], [2, 1])

    def test_effective_dates_and_exact_identifier_boundaries(self):
        with self.client("writer") as writer, self.client("reader", "--read-only") as reader:
            initial = self.call(writer, "remember", dict(CAPTURE, content="ADR-1 use Pub/Sub.",
                                                        source="decision", effective_on="2024-01-01"))
            self.call(writer, "remember", dict(CAPTURE, content="ADR-10 private decoy.",
                                              idempotency_key="longer-id", effective_on="2024-01-01"))
            target = {"id": initial["id"]}
            self.call(writer, "update", dict(target, expected_revision=1, content="ADR-1 use Kafka.",
                                            effective_on="2024-03-01"))
            old, = self.call(reader, "recall", {"query": "ADR-1", "as_of": "2024-02-29"})["matches"]
            new, = self.call(reader, "recall", {"query": "ADR-1", "as_of": "2024-03-01"})["matches"]
            self.assertEqual((old["id"], old["revision"], old["content"]),
                             (initial["id"], 1, "ADR-1 use Pub/Sub."))
            self.assertEqual((new["id"], new["revision"], new["content"]),
                             (initial["id"], 2, "ADR-1 use Kafka."))
            self.call(reader, "recall", {"query": "ADR-1", "as_of": "2024-02-30"}, fails=True)
            self.call(writer, "update", dict(target, expected_revision=2, content="Too early",
                                            effective_on="2024-02-01"), fails=True)
            self.call(writer, "forget", dict(target, expected_revision=2))
            self.assertEqual(self.call(reader, "recall",
                                       {"query": "ADR-1", "as_of": "2024-02-29"})["matches"], [])

    def test_cli_and_mcp_share_a_database(self):
        result = subprocess.run([*self.command(), "--call", "remember", json.dumps(CAPTURE)],
                                check=True, capture_output=True, text=True, timeout=10)
        saved = json.loads(result.stdout)
        with self.client("reader", "--read-only") as reader:
            self.assertEqual(self.call(reader, "get", {"id": saved["id"]})["content"], CAPTURE["content"])

    def test_import_page_is_replayable_and_atomic(self):
        with self.client("writer") as writer:
            original = self.call(writer, "remember", CAPTURE)
            export = self.call(writer, "export_memories", {})
        page = self.db.with_name("export.json")
        page.write_text(json.dumps(export), encoding="utf-8")
        command = [*self.command("--project", "imported"), "--import-page", str(page)]

        def run_import(check=True):
            return subprocess.run(command, check=check, capture_output=True, text=True, timeout=10)

        imported = json.loads(run_import().stdout)
        self.assertEqual(json.loads(run_import().stdout), imported)
        receipt, = imported["receipts"]
        self.assertNotEqual(receipt["id"], original["id"])

        existing, = export["memories"]
        novel = dict(existing, id="novel", content="Uncommitted record.")
        conflicting = dict(existing, content="Changed during replay.")
        page.write_text(json.dumps(dict(export, memories=[novel, conflicting])), encoding="utf-8")
        self.assertNotEqual(run_import(check=False).returncode, 0)
        with self.client("reader", "--project", "imported", "--read-only") as reader:
            records = self.call(reader, "list_recent", {})["memories"]
            self.assertEqual([(r["id"], r["content"]) for r in records],
                             [(receipt["id"], CAPTURE["content"])])

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "optional official MCP SDK unavailable")
    def test_independent_official_sdk_reader(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        with self.client("independent-jsonrpc-writer", "--project", "atlas") as writer:
            saved = self.call(writer, "remember", CAPTURE)

        async def recall():
            params = StdioServerParameters(command=sys.executable,
                                          args=self.command("--project", "atlas", "--read-only")[1:])
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    self.assertIn("recall", [tool.name for tool in tools.tools])
                    result = await session.call_tool("recall", {"query": "ADR-17"})
                    self.assertFalse(result.isError)
                    match, = json.loads(result.content[0].text)["matches"]
                    self.assertEqual((match["id"], match["revision"]), (saved["id"], saved["revision"]))

        asyncio.run(asyncio.wait_for(recall(), 15))
