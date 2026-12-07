from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import selectors
import subprocess
import unittest
from urllib.error import HTTPError
from urllib.parse import urldefrag
from urllib.request import Request, urlopen

import test_mcp


@contextmanager
def dashboard(harness):
    with subprocess.Popen(harness.command("--dashboard", "0"), stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as server:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(server.stdout, selectors.EVENT_READ)
                if not selector.select(timeout=10):
                    raise AssertionError("Dashboard did not start.")
                yield server.stdout.readline().strip()
        finally:
            server.terminate()
            server.wait(timeout=10)


class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.harness = test_mcp.RecallIntegrationTest()
        self.harness.setUp()
        self.addCleanup(self.harness.doCleanups)

    def test_http_and_mcp_round_trip(self):
        with dashboard(self.harness) as launch_url:
            url, token = urldefrag(launch_url)
            origin = url.rstrip("/")

            def call(name, args, headers=None):
                payload = json.dumps({"name": name, "arguments": args}).encode()
                if headers is None:
                    headers = {"Authorization": f"Bearer {token}", "Origin": origin}
                request = Request(url + "api/tool", data=payload,
                                  headers={"Content-Type": "application/json", **headers})
                with urlopen(request, timeout=5) as response:
                    return json.load(response)

            with urlopen(url, timeout=5) as response:
                self.assertIn(b"Recall Ledger", response.read())
                self.assertEqual(response.headers["Cache-Control"], "no-store")
            with urlopen(url + "dashboard.js", timeout=5) as response:
                self.assertIn(b'textContent', response.read())
            for headers in ({}, {"Authorization": f"Bearer {token}", "Origin": "https://example.test"}):
                with self.assertRaises(HTTPError) as response:
                    call("recall", {"query": "ADR-17"}, headers)
                self.assertEqual(response.exception.code, 403)

            created = call("remember", test_mcp.CAPTURE)
            with self.harness.client("dashboard-peer") as peer:
                self.assertEqual(self.harness.call(peer, "get", {"id": created["id"]})["revision"], 1)
                self.harness.call(peer, "update", {"id": created["id"], "expected_revision": 1,
                                                  "content": "ADR-17 now selects Kafka."})
            match, = call("recall", {"query": "ADR-17"})["matches"]
            self.assertEqual((match["id"], match["revision"], match["content"]),
                             (created["id"], 2, "ADR-17 now selects Kafka."))

    @unittest.skipUnless(importlib.util.find_spec("playwright"), "optional Playwright unavailable")
    def test_browser_and_mcp_round_trip(self):
        from playwright.sync_api import expect, sync_playwright

        with sync_playwright() as playwright:
            executable = os.environ.get("RECALL_BROWSER") or playwright.chromium.executable_path
            if not Path(executable).is_file():
                if os.environ.get("RECALL_REQUIRE_BROWSER") == "1":
                    self.fail("Chromium is required but missing.")
                self.skipTest("Chromium executable unavailable")
            with dashboard(self.harness) as launch_url:
                url, _ = urldefrag(launch_url)
                browser = playwright.chromium.launch(executable_path=executable)
                page = browser.new_page()
                page.goto(launch_url)
                page.get_by_label("Memory", exact=True).fill(test_mcp.CAPTURE["content"])
                page.get_by_label("Source", exact=True).fill(test_mcp.CAPTURE["source"])
                page.get_by_role("button", name="Save memory").click()
                expect(page.get_by_role("status")).to_contain_text("Saved revision 1")
                with self.harness.client("browser-verifier") as client:
                    saved, = self.harness.call(client, "recall", {"query": "ADR-17"})["matches"]
                    self.harness.call(client, "update", {"id": saved["id"], "expected_revision": 1,
                                                        "content": "ADR-17 now selects Kafka."})
                page.get_by_label("Query").fill("ADR-17")
                page.get_by_role("button", name="Search", exact=True).click()
                expect(page.get_by_text("ADR-17 now selects Kafka.", exact=True)).to_be_visible()
                expect(page.get_by_text(f"docs/adr/17 · revision 2 · {saved['id']}", exact=True)).to_be_visible()
                self.assertEqual(page.url, url)
                browser.close()
