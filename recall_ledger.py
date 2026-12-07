"""Local Recall Ledger MCP server."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from uuid import uuid4

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
MAX_MESSAGE = 65536
SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    principal TEXT NOT NULL,
    project TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT NOT NULL,
    searchable TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    request_key TEXT NOT NULL,
    UNIQUE (principal, project, request_key)
);
CREATE INDEX IF NOT EXISTS memory_scope ON memories (principal, project);
"""
TOOLS = [
    {
        "name": "remember",
        "description": "Save a note in the configured project. Reuse the same key on retry.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "minLength": 1, "maxLength": 4000},
                "source": {"type": "string", "minLength": 1, "maxLength": 256},
                "idempotency_key": {"type": "string", "minLength": 1, "maxLength": 128},
            },
            "required": ["content", "source", "idempotency_key"],
            "additionalProperties": False,
        },
    },
    {
        "name": "recall",
        "description": "Find notes in the configured project by literal text or identifier.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "minLength": 1, "maxLength": 256},
                "limit": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
]


class ToolError(ValueError):
    """An actionable error safe to return to the client."""


def validate(name, arguments):
    schema = next(tool["inputSchema"] for tool in TOOLS if tool["name"] == name)
    properties = schema["properties"]
    if not isinstance(arguments, dict) or arguments.keys() - properties.keys():
        raise ToolError("Invalid tool arguments.")
    for key in schema["required"]:
        if key not in arguments:
            raise ToolError(f"Missing argument: {key}.")
    for key, value in arguments.items():
        field = properties[key]
        if field["type"] == "integer":
            if type(value) is not int or not field["minimum"] <= value <= field["maximum"]:
                raise ToolError(f"Invalid argument: {key}.")
        elif (not isinstance(value, str) or not value.strip() or "\0" in value
              or len(value) > field["maxLength"]
              or re.search(r"[\ud800-\udfff]", value)):
            raise ToolError(f"Invalid argument: {key}.")


class Ledger:
    def __init__(self, path, principal, project, read_only):
        self.principal = principal
        self.project = project
        self.read_only = read_only
        self.path = path
        if not read_only:
            path.parent.mkdir(parents=True, exist_ok=True)
            with closing(self.connect()) as db:
                db.executescript(SCHEMA)

    def connect(self):
        mode = "ro" if self.read_only else "rwc"
        db = sqlite3.connect(f"{self.path.as_uri()}?mode={mode}", uri=True, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def remember(self, content, source, idempotency_key):
        if self.read_only:
            raise ToolError("This client has read-only access.")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                """SELECT id, captured_at, content, source FROM memories
                   WHERE principal = ? AND project = ? AND request_key = ?""",
                (self.principal, self.project, idempotency_key),
            ).fetchone()
            if row is not None:
                if (row["content"], row["source"]) != (content, source):
                    raise ToolError("That idempotency key already belongs to a different capture.")
                memory_id, captured_at = row["id"], row["captured_at"]
            else:
                memory_id = str(uuid4())
                captured_at = datetime.now(timezone.utc).isoformat()
                db.execute(
                    "INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (memory_id, self.principal, self.project, content, source,
                     f"{content}\n{source}".casefold(), captured_at, idempotency_key),
                )
        return {"id": memory_id, "revision": 1, "project": self.project,
                "source": source, "captured_at": captured_at}

    def recall(self, query, limit=5):
        normalized = query.strip().casefold()
        terms = list(dict.fromkeys(normalized.split()))
        if len(terms) > 16:
            raise ToolError("Use at most 16 search terms.")
        conditions = " AND ".join("instr(searchable, ?) > 0" for _ in terms)
        with closing(self.connect()) as db:
            rows = db.execute(
                f"""SELECT id, content, source, captured_at FROM memories
                    WHERE principal = ? AND project = ? AND {conditions}
                    ORDER BY (instr(searchable, ?) > 0) DESC, captured_at DESC, id
                    LIMIT ?""",
                (self.principal, self.project, *terms, normalized, limit),
            ).fetchall()
        return {"project": self.project, "mode": "lexical",
                "matches": [dict(row, revision=1) for row in rows]}


def result_payload(value, error=False):
    return {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
            "isError": error}


def rpc_error(code, message):
    return {"error": {"code": code, "message": message}}


class Protocol:
    def __init__(self, ledger):
        self.ledger = ledger
        self.phase = "new"

    def dispatch(self, method, params):
        if method == "initialize":
            if self.phase != "new":
                return rpc_error(-32600, "Already initialized.")
            version = params.get("protocolVersion")
            if not isinstance(version, str):
                return rpc_error(-32602, "Missing protocol version.")
            self.phase = "initializing"
            return {"result": {
                "protocolVersion": version if version in VERSIONS else VERSIONS[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "recall-ledger", "version": "0.1.0"},
            }}
        if method == "ping":
            return {"result": {}}
        if self.phase != "ready":
            return rpc_error(-32600, "Initialize the MCP session first.")
        if method == "tools/list":
            return {"result": {"tools": TOOLS}}
        if method != "tools/call":
            return rpc_error(-32601, "Method not found.")
        name = params.get("name")
        if name not in ("remember", "recall"):
            return rpc_error(-32602, "Unknown tool.")
        arguments = params.get("arguments", {})
        try:
            validate(name, arguments)
            operation = self.ledger.remember if name == "remember" else self.ledger.recall
            return {"result": result_payload(operation(**arguments))}
        except ToolError as error:
            return {"result": result_payload({"error": str(error)}, error=True)}
        except sqlite3.Error:
            return {"result": result_payload({"error": "Storage unavailable. Retry with the same capture key."}, error=True)}

    def handle(self, request):
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return dict(rpc_error(-32600, "Invalid request."), id=None)
        method = request.get("method")
        request_id = request.get("id")
        if not isinstance(method, str) or ("id" in request and type(request_id) not in (int, str)):
            return dict(rpc_error(-32600, "Invalid request."), id=None)
        params = request.get("params", {})
        if "id" not in request:
            if method == "notifications/initialized" and self.phase == "initializing":
                self.phase = "ready"
            return None
        if not isinstance(params, dict):
            return dict(rpc_error(-32602, "Invalid params."), id=request_id)
        return dict(self.dispatch(method, params), id=request_id)


def serve(ledger):
    protocol = Protocol(ledger)
    while line := sys.stdin.buffer.readline(MAX_MESSAGE + 1):
        if len(line) > MAX_MESSAGE:
            while line and not line.endswith(b"\n"):
                line = sys.stdin.buffer.readline(MAX_MESSAGE + 1)
            response = dict(rpc_error(-32700, "Message too large."), id=None)
        else:
            try:
                request = json.loads(line.decode("utf-8"))
            except (ValueError, RecursionError):
                response = dict(rpc_error(-32700, "Parse error."), id=None)
            else:
                response = protocol.handle(request)
        if response is not None:
            print(json.dumps(dict(response, jsonrpc="2.0")), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path.home() / ".recall-ledger" / "memory.sqlite3")
    parser.add_argument("--principal", default="local")
    parser.add_argument("--project", default="personal")
    parser.add_argument("--read-only", action="store_true")
    args = parser.parse_args()
    for value in (args.principal, args.project):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", value):
            parser.error("Use lowercase letters, digits, hyphens or underscores for scope names.")
    os.umask(0o077)
    try:
        ledger = Ledger(args.db.expanduser().resolve(), args.principal, args.project, args.read_only)
    except (OSError, sqlite3.Error):
        parser.exit(1, "Recall Ledger could not open or initialize storage.\n")
    serve(ledger)


if __name__ == "__main__":
    main()
