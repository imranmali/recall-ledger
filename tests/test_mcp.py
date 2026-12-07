import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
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
            self.assertEqual([tool["name"] for tool in writer("tools/list")["result"]["tools"]],
                             ["remember", "recall"])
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
