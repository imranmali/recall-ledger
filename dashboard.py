"""Loopback-only dashboard for a single trusted local operator."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets

from recall_ledger import Protocol


def serve_dashboard(ledger, port):
    page = Path(__file__).with_name("dashboard.html").read_bytes()
    token = secrets.token_urlsafe(32)
    protocol = Protocol(ledger)
    protocol.phase = "ready"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send_body(self, status, body, content_type="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; "
                             "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def allowed_host(self):
            return self.headers.get("Host") == authority

        def do_GET(self):
            if self.allowed_host() and self.path == "/":
                self.send_body(200, page, "text/html; charset=utf-8")
            elif self.allowed_host() and self.path == "/dashboard.js":
                self.send_body(200, script, "text/javascript; charset=utf-8")
            else:
                self.send_body(404, b"{}")

        def do_POST(self):
            if not self.allowed_host() or self.path != "/api/tool":
                self.send_body(404, b"{}")
                return
            supplied = self.headers.get("Authorization", "").encode()
            if (self.headers.get("Origin") != origin or
                    not secrets.compare_digest(supplied, f"Bearer {token}".encode())):
                self.send_body(403, b'{"error":"Open the local dashboard link from your terminal."}')
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 65536 or self.headers.get_content_type() != "application/json":
                    raise ValueError
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError
            except (ValueError, RecursionError):
                self.send_body(400, b'{"error":"Invalid tool request."}')
                return
            response = protocol.dispatch("tools/call", payload)
            result = response.get("result")
            if result is None:
                self.send_body(400, b'{"error":"Unknown tool."}')
            else:
                self.send_body(422 if result["isError"] else 200,
                               result["content"][0]["text"].encode("utf-8"))

    script = Path(__file__).with_name("dashboard.js").read_bytes()
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        authority = f"127.0.0.1:{server.server_port}"
        origin = f"http://{authority}"
        print(f"{origin}/#{token}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
