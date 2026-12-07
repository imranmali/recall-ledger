"""Local Recall Ledger MCP server."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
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
                "effective_on": {"type": "string", "minLength": 10, "maxLength": 10},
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
                "as_of": {"type": "string", "minLength": 10, "maxLength": 10},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
]


ID = {"type": "string", "minLength": 1, "maxLength": 36}
REVISION = {"type": "integer", "minimum": 1, "maximum": 2147483647}
DAY = TOOLS[0]["inputSchema"]["properties"]["effective_on"]
BODY = TOOLS[0]["inputSchema"]["properties"]["content"]
PAGE = {"type": "integer", "minimum": 1, "maximum": 10, "default": 5}


def tool_schema(name, description, required, optional=None, read_only=False):
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": {**required, **(optional or {})},
            "required": list(required),
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": read_only},
    }


TARGET = {"id": ID, "expected_revision": REVISION}
TOOLS += [
    tool_schema("get", "Read a live memory or one historical revision.",
                {"id": ID}, {"revision": REVISION}, read_only=True),
    tool_schema("update", "Replace a live memory's text if the expected revision matches.",
                {**TARGET, "content": BODY}, {"effective_on": DAY}),
    tool_schema("append", "Append text to a live memory if the expected revision matches.",
                {**TARGET, "content": BODY}, {"effective_on": DAY}),
    tool_schema("history", "List older revisions of a live memory, newest first.",
                {"id": ID}, {"before_revision": REVISION, "limit": PAGE}, read_only=True),
    tool_schema("forget", "Move a live memory into the trash.", TARGET),
    tool_schema("restore", "Restore a trashed memory.", TARGET),
    tool_schema("list_recent", "List recently captured memories or inspect trash.",
                {}, {"before_id": ID, "limit": PAGE, "trashed": {"type": "boolean"}},
                read_only=True),
    tool_schema("export_memories", "Export a page of live current records in JSON. Use history for older revisions.",
                {}, {"before_id": ID, "limit": PAGE}, read_only=True),
]
TOOL_NAMES = {tool["name"] for tool in TOOLS}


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
        elif field["type"] == "boolean":
            if type(value) is not bool:
                raise ToolError(f"Invalid argument: {key}.")
        elif (not isinstance(value, str) or not value.strip() or "\0" in value
              or len(value) > field["maxLength"]
              or re.search(r"[\ud800-\udfff]", value)):
            raise ToolError(f"Invalid argument: {key}.")


def check_day(value):
    if value is None:
        return
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ToolError("Use a UTC calendar date in YYYY-MM-DD format.")
    try:
        day = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as error:
        raise ToolError("Invalid calendar date.") from error
    if day > datetime.now(timezone.utc).date():
        raise ToolError("Future dates are not supported.")


class Ledger:
    def __init__(self, path, principal, project, read_only):
        self.principal = principal
        self.project = project
        self.read_only = read_only
        self.path = path
        if not read_only:
            path.parent.mkdir(parents=True, exist_ok=True)
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    db.execute(SCHEMA)
                    db.execute("ALTER TABLE memories ADD COLUMN revision INTEGER NOT NULL DEFAULT 1")
                    db.execute("ALTER TABLE memories ADD COLUMN trashed INTEGER NOT NULL DEFAULT 0")
                    db.execute("""CREATE TABLE memory_revisions (
                        memory_id TEXT NOT NULL REFERENCES memories(id),
                        revision INTEGER NOT NULL,
                        content TEXT NOT NULL,
                        recorded_at TEXT NOT NULL,
                        operation TEXT NOT NULL,
                        PRIMARY KEY (memory_id, revision)
                    )""")
                    db.execute("""INSERT INTO memory_revisions
                                  SELECT id, 1, content, captured_at, 'remember' FROM memories""")
                    db.execute("""CREATE INDEX IF NOT EXISTS memory_scope
                                  ON memories (principal, project)""")
                    db.execute("""CREATE INDEX IF NOT EXISTS memory_recent
                                  ON memories (principal, project, trashed, captured_at, id)""")
                    db.execute("PRAGMA user_version = 1")
                if version in (0, 1):
                    db.execute("ALTER TABLE memory_revisions ADD COLUMN effective_on TEXT")
                    db.execute("PRAGMA user_version = 2")
                elif version != 2:
                    raise sqlite3.DatabaseError("Unsupported database schema.")

    def connect(self):
        mode = "ro" if self.read_only else "rwc"
        db = sqlite3.connect(f"{self.path.as_uri()}?mode={mode}", uri=True, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def remember(self, content, source, idempotency_key, effective_on=None):
        self.require_write()
        check_day(effective_on)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.capture(db, content, source, idempotency_key, effective_on)

    def capture(self, db, content, source, idempotency_key, effective_on):
        row = db.execute(
            """SELECT m.id, m.captured_at, initial.content, initial.effective_on, m.source, m.trashed
               FROM memories AS m JOIN memory_revisions AS initial
               ON initial.memory_id = m.id AND initial.revision = 1
               WHERE m.principal = ? AND m.project = ? AND m.request_key = ?""",
            (self.principal, self.project, idempotency_key),
        ).fetchone()
        if row is not None:
            if row["trashed"]:
                raise ToolError("That capture key is reserved by a trashed memory.")
            if (row["content"], row["source"], row["effective_on"]) != (content, source, effective_on):
                raise ToolError("That idempotency key already belongs to a different capture.")
            memory_id, captured_at = row["id"], row["captured_at"]
        else:
            memory_id = str(uuid4())
            captured_at = datetime.now(timezone.utc).isoformat()
            db.execute(
                """INSERT INTO memories
                   (id, principal, project, content, source, searchable, captured_at, request_key)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (memory_id, self.principal, self.project, content, source,
                 f"{content}\n{source}".casefold(), captured_at, idempotency_key),
            )
            self.record_revision(db, memory_id, 1, content, captured_at, "remember", effective_on)
        return {"id": memory_id, "revision": 1, "project": self.project,
                "source": source, "captured_at": captured_at}

    def import_page(self, source_file):
        self.require_write()
        with source_file.open("rb") as stream:
            raw = stream.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            raise ToolError("Import one export page at a time (256 KiB maximum).")
        payload = json.loads(raw)
        if (not isinstance(payload, dict) or type(payload.get("format_version")) is not int
                or payload["format_version"] != 1
                or not isinstance(payload.get("memories"), list)
                or len(payload["memories"]) > PAGE["maximum"]):
            raise ToolError("Expected a version 1 export page.")

        captures = []
        for record in payload["memories"]:
            if (not isinstance(record, dict) or not isinstance(record.get("id"), str)
                    or not 1 <= len(record["id"]) <= ID["maxLength"]
                    or type(record.get("revision")) is not int
                    or not 1 <= record["revision"] <= REVISION["maximum"]):
                raise ToolError("Every imported record requires an ID and revision.")
            identity = json.dumps([record["id"], record["revision"]]).encode()
            arguments = {"content": record.get("content"), "source": record.get("source"),
                         "idempotency_key": "import:" + hashlib.sha256(identity).hexdigest()}
            validate("remember", arguments)
            captures.append(arguments)

        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            receipts = [self.capture(db, effective_on=None, **capture) for capture in captures]
        return {"project": self.project, "receipts": receipts}


    def recall(self, query, limit=5, as_of=None):
        check_day(as_of)
        normalized = query.strip().casefold()
        terms = list(dict.fromkeys(normalized.split()))
        if len(terms) > 16:
            raise ToolError("Use at most 16 search terms.")
        identifier = re.fullmatch(r"[a-z]+-[0-9]+", normalized)
        conditions = (
            "CASE WHEN instr(searchable, ?) > 0 THEN identifier_match(searchable) ELSE 0 END = 1" if identifier else
            " AND ".join("instr(searchable, ?) > 0" for _ in terms)
        )
        bindings = (self.principal, self.project)
        if as_of is None:
            candidates = """SELECT id, content, source, captured_at, revision, searchable
                            FROM memories WHERE principal = ? AND project = ? AND trashed = 0"""
        else:
            candidates = """SELECT m.id, r.content, m.source, m.captured_at, r.revision,
                                   fold(r.content || char(10) || m.source) AS searchable
                            FROM memories AS m JOIN memory_revisions AS r
                              ON r.memory_id = m.id AND r.revision = (
                                 SELECT MAX(previous.revision) FROM memory_revisions AS previous
                                 WHERE previous.memory_id = m.id
                                   AND coalesce(previous.effective_on, substr(previous.recorded_at, 1, 10)) <= ?
                              )
                            WHERE m.principal = ? AND m.project = ? AND m.trashed = 0
                              AND r.operation <> 'forget'"""
            bindings = (as_of, *bindings)
        with closing(self.connect()) as db:
            db.create_function("fold", 1, str.casefold, deterministic=True)
            if identifier:
                pattern = re.compile(r"(?<![\w-])" + re.escape(normalized) + r"(?![\w-])")
                db.create_function("identifier_match", 1, lambda body: bool(pattern.search(body)),
                                   deterministic=True)
            rows = db.execute(
                f"""SELECT id, content, source, captured_at, revision FROM ({candidates})
                    WHERE {conditions}
                    ORDER BY (instr(searchable, ?) > 0) DESC, captured_at DESC, id
                    LIMIT ?""",
                (*bindings, *terms, normalized, limit),
            ).fetchall()
        return {"project": self.project, "mode": "lexical", "matches": [dict(row) for row in rows]}

    def require_write(self):
        if self.read_only:
            raise ToolError("This client has read-only access.")

    def target(self, db, memory_id, trashed=False):
        row = db.execute(
            """SELECT id, content, source, captured_at, revision, trashed FROM memories
               WHERE id = ? AND principal = ? AND project = ? AND trashed = ?""",
            (memory_id, self.principal, self.project, trashed),
        ).fetchone()
        if row is None:
            raise ToolError("Memory not found.")
        return row

    @staticmethod
    def record_revision(db, memory_id, revision, content, recorded_at, operation, effective_on=None):
        db.execute("INSERT INTO memory_revisions VALUES (?, ?, ?, ?, ?, ?)",
                   (memory_id, revision, content, recorded_at, operation, effective_on))

    def change(self, operation, memory_id, expected_revision, content=None, effective_on=None):
        self.require_write()
        check_day(effective_on)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = self.target(db, memory_id, trashed=operation == "restore")
            if row["revision"] != expected_revision:
                raise ToolError("Revision changed. Read the current revision before retrying.")
            if operation == "append":
                content = f"{row['content']}\n{content}"
            if content is None:
                content = row["content"]
            if len(content) > BODY["maxLength"]:
                raise ToolError("The resulting memory exceeds 4,000 characters.")
            previous_day = db.execute(
                """SELECT coalesce(effective_on, substr(recorded_at, 1, 10))
                   FROM memory_revisions WHERE memory_id = ? AND revision = ?""",
                (memory_id, expected_revision),
            ).fetchone()[0]
            if effective_on is not None and effective_on < previous_day:
                raise ToolError("The effective date precedes the previous revision.")
            revision = row["revision"] + 1
            trashed = operation == "forget"
            now = datetime.now(timezone.utc).isoformat()
            db.execute(
                """UPDATE memories SET content = ?, searchable = ?, revision = ?, trashed = ?
                   WHERE id = ?""",
                (content, f"{content}\n{row['source']}".casefold(), revision, trashed, memory_id),
            )
            self.record_revision(db, memory_id, revision, content, now, operation, effective_on)
        return {"id": memory_id, "project": self.project, "revision": revision, "trashed": trashed}

    def update(self, id, expected_revision, content, effective_on=None):
        return self.change("update", id, expected_revision, content, effective_on)

    def append(self, id, expected_revision, content, effective_on=None):
        return self.change("append", id, expected_revision, content, effective_on)

    def forget(self, id, expected_revision):
        return self.change("forget", id, expected_revision)

    def restore(self, id, expected_revision):
        return self.change("restore", id, expected_revision)

    def get(self, id, revision=None):
        with closing(self.connect()) as db:
            db.execute("BEGIN")
            row = self.target(db, id)
            result = dict(row)
            result.pop("trashed")
            if revision is not None:
                historical = db.execute(
                    "SELECT revision, content, recorded_at, operation, effective_on FROM memory_revisions "
                    "WHERE memory_id = ? AND revision = ?", (id, revision),
                ).fetchone()
                if historical is None:
                    raise ToolError("Revision not found.")
                result.update(dict(historical))
        return result

    def history(self, id, before_revision=None, limit=5):
        with closing(self.connect()) as db:
            db.execute("BEGIN")
            current = self.target(db, id)
            rows = db.execute(
                """SELECT revision, content, recorded_at, operation, effective_on FROM memory_revisions
                   WHERE memory_id = ? AND revision < ? ORDER BY revision DESC LIMIT ?""",
                (id, before_revision if before_revision is not None else current["revision"] + 1, limit + 1),
            ).fetchall()
        return {"id": id, "revisions": [dict(row) for row in rows[:limit]],
                "next_before_revision": rows[limit - 1]["revision"] if len(rows) > limit else None}

    def list_recent(self, before_id=None, limit=5, trashed=False):
        if trashed:
            self.require_write()
        with closing(self.connect()) as db:
            db.execute("BEGIN")
            boundary = self.target(db, before_id, trashed) if before_id else None
            cursor = (boundary["captured_at"], boundary["id"]) if boundary else None
            rows = db.execute(
                """SELECT id, content, source, captured_at, revision FROM memories
                   WHERE principal = ? AND project = ? AND trashed = ?
                   AND (? IS NULL OR (captured_at, id) < (?, ?))
                   ORDER BY captured_at DESC, id DESC LIMIT ?""",
                (self.principal, self.project, trashed, before_id,
                 *(cursor or (None, None)), limit + 1),
            ).fetchall()
        memories = [dict(row) for row in rows[:limit]]
        if trashed:
            for memory in memories:
                memory.pop("content")
                memory.pop("source")
        return {"project": self.project, "memories": memories,
                "next_before_id": rows[limit - 1]["id"] if len(rows) > limit else None}

    def export_memories(self, before_id=None, limit=5):
        return {"format_version": 1, **self.list_recent(before_id=before_id, limit=limit)}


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
                "serverInfo": {"name": "recall-ledger", "version": "0.3.0"},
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
        if not isinstance(name, str) or name not in TOOL_NAMES:
            return rpc_error(-32602, "Unknown tool.")
        arguments = params.get("arguments", {})
        try:
            validate(name, arguments)
            operation = getattr(self.ledger, name)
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


def backup_database(source, destination):
    """Write a consistent snapshot to a new file without changing the source."""
    source = source.expanduser().resolve()
    destination = destination.expanduser().absolute()
    with closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True, timeout=5)) as original:
        descriptor = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(descriptor)
        try:
            with closing(sqlite3.connect(destination)) as snapshot:
                original.backup(snapshot)
        except BaseException:
            destination.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path.home() / ".recall-ledger" / "memory.sqlite3")
    parser.add_argument("--principal", default="local")
    parser.add_argument("--project", default="personal")
    parser.add_argument("--read-only", action="store_true")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--import-page", type=Path, help="Import one JSON export page into the configured project")
    action.add_argument("--dashboard", type=int, metavar="PORT",
                        help="Serve the local dashboard. Use 0 for an available port.")
    action.add_argument("--call", nargs=2, metavar=("TOOL", "JSON"),
                        help="Call a local tool once and print JSON")
    action.add_argument("--backup-to", type=Path, help="Copy the entire local database to a new file and exit")
    args = parser.parse_args()
    for value in (args.principal, args.project):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", value):
            parser.error("Use lowercase letters, digits, hyphens or underscores for scope names.")
    os.umask(0o077)
    if args.backup_to is not None:
        try:
            backup_database(args.db, args.backup_to)
        except (OSError, sqlite3.Error):
            parser.exit(1, "Backup failed. Check the source database and use a new destination file.\n")
        return
    try:
        ledger = Ledger(args.db.expanduser().resolve(), args.principal, args.project, args.read_only)
    except (OSError, sqlite3.Error):
        parser.exit(1, "Recall Ledger could not open or initialize storage.\n")
    if args.import_page is not None:
        try:
            print(json.dumps(ledger.import_page(args.import_page.expanduser())))
        except (ValueError, RecursionError, OSError, sqlite3.Error) as error:
            message = str(error) if isinstance(error, ToolError) else "Invalid export or unavailable storage."
            parser.exit(1, message + "\n")
        return
    if args.dashboard is not None:
        if not 0 <= args.dashboard <= 65535:
            parser.error("Use a dashboard port from 0 to 65535.")
        from dashboard import serve_dashboard
        try:
            serve_dashboard(ledger, args.dashboard)
        except OSError:
            parser.exit(1, "Could not start the local dashboard. Check the port.\n")
        return
    if args.call:
        name, raw = args.call
        try:
            if name not in TOOL_NAMES:
                raise ToolError("Unknown tool.")
            params = json.loads(raw)
            validate(name, params)
            print(json.dumps(getattr(ledger, name)(**params)))
        except (ValueError, RecursionError, sqlite3.Error) as error:
            message = str(error) if isinstance(error, ToolError) else "Invalid JSON or unavailable database."
            parser.exit(1, message + "\n")
        return
    serve(ledger)


if __name__ == "__main__":
    main()
