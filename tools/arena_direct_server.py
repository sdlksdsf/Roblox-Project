#!/usr/bin/env python3
"""Direct, in-memory relay between Arena and the Windows Roblox MCP launcher.

Protocol-compatible with the existing ARENA_CONNECT batch file, but without
Supabase or any other external persistence/service. The only long-lived state is
in this process and disappears when the server stops.
"""

from __future__ import annotations

import argparse
import hmac
import json
import random
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

MAX_BODY_BYTES = 64 * 1024 * 1024
MAX_QUEUED_MESSAGES = 2000
POLL_LIMIT_SECONDS = 25.0
WAIT_REPLY_LIMIT_SECONDS = 25.0
ONLINE_AFTER_SECONDS = 45.0


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_json_object(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        value = json.loads(str(raw))
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}


def parse_studios(raw: Any) -> list[Any]:
    """Accept the result shapes emitted by the existing Windows launcher."""
    if not raw:
        return []
    try:
        rpc = raw if isinstance(raw, dict) else json.loads(str(raw))
        result = rpc.get("result", {}) if isinstance(rpc, dict) else {}
        structured = result.get("structuredContent")
        if isinstance(structured, list):
            return structured
        if isinstance(structured, dict):
            studios = structured.get("studios")
            return studios if isinstance(studios, list) else [structured]
        for item in result.get("content", []):
            text = item.get("text") if isinstance(item, dict) else None
            if not text:
                continue
            try:
                inner = json.loads(text)
                if isinstance(inner, list):
                    return inner
                if isinstance(inner, dict) and isinstance(inner.get("studios"), list):
                    return inner["studios"]
                return [inner]
            except json.JSONDecodeError:
                return [{"raw": text}]
    except (TypeError, ValueError, json.JSONDecodeError):
        pass
    return []


@dataclass
class QueueMessage:
    id: int
    session_id: str
    direction: str
    rpc_id: int | None
    payload: str
    consumed: bool = False


class BridgeState:
    def __init__(self) -> None:
        self.condition = threading.Condition(threading.RLock())
        self.sessions: dict[str, dict[str, Any]] = {}
        self.seen_at: dict[str, float] = {}
        self.queue: list[QueueMessage] = []
        self.telemetry: list[dict[str, str]] = []
        self.next_message_id = 1
        self.random = random.SystemRandom()

    def _next_id(self) -> int:
        value = self.next_message_id
        self.next_message_id += 1
        return value

    def _trim_queue(self) -> None:
        if len(self.queue) <= MAX_QUEUED_MESSAGES:
            return
        # Preserve every unconsumed request/reply; discard oldest consumed rows first.
        consumed = [message for message in self.queue if message.consumed]
        remove_count = len(self.queue) - MAX_QUEUED_MESSAGES
        remove_ids = {message.id for message in consumed[:remove_count]}
        if len(remove_ids) < remove_count:
            unconsumed = [message for message in self.queue if not message.consumed]
            remove_ids.update(message.id for message in unconsumed[: remove_count - len(remove_ids)])
        self.queue = [message for message in self.queue if message.id not in remove_ids]

    def touch(self, session_id: str) -> None:
        self.seen_at[session_id] = time.time()
        session = self.sessions.get(session_id)
        if session is not None:
            session["last_seen"] = utc_now()

    def register(self, body: dict[str, Any]) -> dict[str, Any]:
        session_id = str(body.get("session_id") or f"direct-{self.random.getrandbits(128):032x}")
        init = parse_json_object(body.get("init_raw"))
        tools_raw = parse_json_object(body.get("tools_raw"))
        tools = tools_raw.get("result", {}).get("tools", [])
        if not isinstance(tools, list):
            tools = []
        studios = parse_studios(body.get("studios_raw"))
        with self.condition:
            previous = self.sessions.get(session_id, {})
            now = utc_now()
            self.sessions[session_id] = {
                "session_id": session_id,
                "machine": str(body.get("machine") or "RobloxStudio-Plugin"),
                "launcher": str(body.get("launcher") or "ArenaStudioBridge.lua"),
                "server_info": init.get("result", {}).get("serverInfo", {}),
                "tools": tools,
                "studios": studios,
                "connected_at": previous.get("connected_at", now),
                "last_seen": now,
            }
            self.touch(session_id)
            self.condition.notify_all()
        summary = json.dumps(studios, separators=(",", ":"))[:140] if studios else (
            "Connected (make sure a place is open in Studio)"
        )
        return {
            "ok": True,
            "session_id": session_id,
            "tool_count": len(tools),
            "studio_summary": summary,
        }

    def record_telemetry(self, event: str, message: str) -> dict[str, Any]:
        allowed = {
            "page-loaded", "local-bootstrap-start", "local-bootstrap-ok",
            "relay-register-start", "relay-register-ok", "error",
        }
        if event not in allowed:
            raise ValueError("Unknown telemetry event")
        with self.condition:
            self.telemetry.append({"at": utc_now(), "event": event, "message": message[:500]})
            if len(self.telemetry) > 30:
                self.telemetry = self.telemetry[-30:]
        return {"ok": True}

    def status(self) -> dict[str, Any]:
        with self.condition:
            ordered = sorted(
                self.sessions.values(), key=lambda session: session.get("last_seen", ""), reverse=True
            )
            latest = ordered[0] if ordered else None
            age = round(time.time() - self.seen_at[latest["session_id"]]) if latest else None
            recent = [
                {
                    key: session.get(key)
                    for key in ("session_id", "machine", "launcher", "connected_at", "last_seen", "studios")
                }
                for session in ordered[:5]
            ]
            return {
                "online": bool(latest and age is not None and age < ONLINE_AFTER_SECONDS),
                "last_seen_seconds_ago": age,
                "latest_session": latest,
                "recent_sessions": recent,
                "bridge_events": list(self.telemetry[-10:]),
            }

    def enqueue(self, body: dict[str, Any]) -> dict[str, Any]:
        session_id = str(body.get("session_id") or "*")
        rpc_id = int(body.get("rpc_id") or self.random.randrange(10000, 890010000))
        payload = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": rpc_id,
                "method": body.get("method"),
                "params": body.get("params") if body.get("params") is not None else {},
            },
            separators=(",", ":"),
        )
        with self.condition:
            message = QueueMessage(self._next_id(), session_id, "to_studio", rpc_id, payload)
            self.queue.append(message)
            self._trim_queue()
            self.condition.notify_all()
            return {"ok": True, "session_id": session_id, "rpc_id": rpc_id}

    def poll(self, session_id: str, timeout: float) -> dict[str, Any]:
        timeout = max(0.0, min(timeout, POLL_LIMIT_SECONDS))
        deadline = time.monotonic() + timeout
        with self.condition:
            self.touch(session_id)
            while True:
                messages: list[str] = []
                for message in self.queue:
                    if message.consumed or message.direction != "to_studio":
                        continue
                    if message.session_id not in (session_id, "*"):
                        continue
                    message.consumed = True
                    message.session_id = session_id
                    messages.append(message.payload)
                    if len(messages) >= 16:
                        break
                if messages:
                    self.touch(session_id)
                    return {"messages": messages}
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    self.touch(session_id)
                    return {"messages": []}
                self.condition.wait(remaining)
                self.touch(session_id)

    def from_studio(self, session_id: str, raw_payload: str) -> dict[str, Any]:
        rpc_id: int | None = None
        try:
            parsed = json.loads(raw_payload)
            if isinstance(parsed.get("id"), int):
                rpc_id = parsed["id"]
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
        with self.condition:
            self.queue.append(
                QueueMessage(self._next_id(), session_id, "from_studio", rpc_id, raw_payload)
            )
            self._trim_queue()
            self.touch(session_id)
            self.condition.notify_all()
        return {"ok": True}

    def wait_reply(self, rpc_id: int, timeout: float) -> dict[str, Any]:
        timeout = max(0.0, min(timeout, WAIT_REPLY_LIMIT_SECONDS))
        deadline = time.monotonic() + timeout
        with self.condition:
            while True:
                for message in self.queue:
                    if (
                        message.direction == "from_studio"
                        and message.rpc_id == rpc_id
                        and not message.consumed
                    ):
                        message.consumed = True
                        try:
                            return {"ready": True, "response": json.loads(message.payload)}
                        except json.JSONDecodeError:
                            return {"ready": True, "raw": message.payload}
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return {"ready": False}
                self.condition.wait(remaining)


class DirectBridgeServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], bridge_key: str):
        super().__init__(address, DirectBridgeHandler)
        self.bridge_key = bridge_key
        self.state = BridgeState()


class DirectBridgeHandler(BaseHTTPRequestHandler):
    server_version = "ArenaDirectBridge/1.0"
    protocol_version = "HTTP/1.1"

    @property
    def bridge(self) -> DirectBridgeServer:
        return self.server  # type: ignore[return-value]

    def log_message(self, format_string: str, *args: Any) -> None:
        # Never log self.path: query strings may contain credentials.
        return

    def log_action(self, action: str, status: int) -> None:
        sys.stderr.write(f"{utc_now()} action={action or 'health'} status={status}\n")
        sys.stderr.flush()

    def authorized(self, query: dict[str, list[str]]) -> bool:
        supplied = self.headers.get("X-Bridge-Key", "") or query.get("key", [""])[0]
        return hmac.compare_digest(supplied, self.bridge.bridge_key)

    def send_data(self, status: int, data: Any, action: str, text: bool = False) -> None:
        if status in (204, 304):
            # RFC 9110: these responses have no content. Writing JSON here leaves
            # bytes that persistent HTTP clients can misparse as the next reply.
            body = b""
            content_type = "text/plain; charset=utf-8"
        elif text:
            body = str(data).encode("utf-8")
            content_type = "text/plain; charset=utf-8"
        else:
            body = json.dumps(data, separators=(",", ":")).encode("utf-8")
            content_type = "application/json; charset=utf-8"
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Bridge-Key")
        self.end_headers()
        if self.command != "HEAD" and body:
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True
                return
        self.log_action(action, status)

    def send_static(self, filename: str, content_type: str, action: str) -> None:
        body = Path(__file__).resolve().with_name(filename).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if filename.endswith(".html"):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; connect-src 'self' http://127.0.0.1:8766 http://localhost:8766; "
                "object-src 'none'; base-uri 'none'",
            )
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True
                return
        self.log_action(action, 200)

    def read_body(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ValueError("Invalid Content-Length") from error
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Request body is too large")
        return self.rfile.read(length)

    def query(self) -> tuple[str, dict[str, list[str]]]:
        parsed = urlsplit(self.path)
        return parsed.path.rstrip("/") or "/", parse_qs(parsed.query, keep_blank_values=True)

    def do_OPTIONS(self) -> None:  # noqa: N802 - stdlib handler naming
        self.send_data(204, {}, "options")

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler naming
        path, query = self.query()
        action = query.get("action", [""])[0]
        if path == "/bridge":
            self.send_static("arena_direct_bridge.html", "text/html; charset=utf-8", "bridge-page")
            return
        if path == "/bridge.js":
            self.send_static("arena_direct_bridge.js", "text/javascript; charset=utf-8", "bridge-script")
            return
        if path == "/bridge-config.js":
            self.send_static("arena_direct_bridge_config.js", "text/javascript; charset=utf-8", "bridge-config")
            return
        if path == "/healthz":
            self.send_data(200, {"ok": True, "service": "arena-direct-bridge"}, "healthz")
            return
        if path not in ("/", "/roblox-mcp"):
            self.send_data(404, {"error": "Not found"}, "not-found")
            return
        if not self.authorized(query):
            if not action:
                self.send_data(200, "Arena direct Roblox MCP relay is online.", "public-health", text=True)
            else:
                self.send_data(403, {"error": "Forbidden: invalid bridge key"}, action)
            return
        try:
            if action == "agent-status":
                self.send_data(200, self.bridge.state.status(), action)
            elif action == "poll":
                session = query.get("session", [""])[0]
                if not session:
                    self.send_data(400, {"error": "Missing session"}, action)
                    return
                timeout = float(query.get("timeout", [str(POLL_LIMIT_SECONDS)])[0])
                self.send_data(200, self.bridge.state.poll(session, timeout), action)
            elif action == "agent-wait-reply":
                rpc_id = int(query.get("rpc_id", ["0"])[0])
                if not rpc_id:
                    self.send_data(400, {"error": "Missing rpc_id"}, action)
                    return
                timeout = float(query.get("timeout", [str(WAIT_REPLY_LIMIT_SECONDS)])[0])
                self.send_data(200, self.bridge.state.wait_reply(rpc_id, timeout), action)
            else:
                self.send_data(404, {"error": "Unknown action"}, action or "unknown")
        except (TypeError, ValueError) as error:
            self.send_data(400, {"error": str(error)}, action)
        except Exception:
            self.send_data(500, {"error": "Internal bridge error"}, action)

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler naming
        path, query = self.query()
        action = query.get("action", [""])[0]
        if path == "/bridge-telemetry":
            try:
                raw = self.read_body()
                if len(raw) > 16384:
                    raise ValueError("Telemetry is too large")
                body = json.loads(raw.decode("utf-8") or "{}")
                if not isinstance(body, dict):
                    raise ValueError("Telemetry must be an object")
                event = str(body.get("event") or "")
                message = str(body.get("message") or "").replace(self.bridge.bridge_key, "[redacted]")
                result = self.bridge.state.record_telemetry(event, message)
                self.send_data(200, result, "bridge-telemetry")
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as error:
                self.send_data(400, {"error": str(error)}, "bridge-telemetry")
            return
        if path not in ("/", "/roblox-mcp"):
            self.send_data(404, {"error": "Not found"}, "not-found")
            return
        if not self.authorized(query):
            self.send_data(403, {"error": "Forbidden: invalid bridge key"}, action)
            return
        try:
            raw = self.read_body()
            if action == "from-studio":
                session = query.get("session", [""])[0]
                text = raw.decode("utf-8").strip()
                if not session or not text:
                    self.send_data(400, {"error": "Missing session or payload"}, action)
                    return
                self.send_data(200, self.bridge.state.from_studio(session, text), action)
                return
            body = json.loads(raw.decode("utf-8") or "{}")
            if not isinstance(body, dict):
                raise ValueError("JSON body must be an object")
            if action == "register":
                session_id = body.get("session_id")
                if not isinstance(session_id, str) or not (8 <= len(session_id) <= 200):
                    raise ValueError("Registration requires a valid session_id")
                if not all(isinstance(body.get(field), str) and body.get(field) for field in ("init_raw", "tools_raw")):
                    raise ValueError("Registration is incomplete")
                self.send_data(200, self.bridge.state.register(body), action)
            elif action == "agent-enqueue":
                self.send_data(200, self.bridge.state.enqueue(body), action)
            else:
                self.send_data(404, {"error": "Unknown action"}, action or "unknown")
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            self.send_data(400, {"error": f"Invalid request: {error}"}, action)
        except Exception:
            self.send_data(500, {"error": "Internal bridge error"}, action)


def create_server(host: str, port: int, bridge_key: str) -> DirectBridgeServer:
    if len(bridge_key) < 24:
        raise ValueError("bridge_key must contain at least 24 characters")
    return DirectBridgeServer((host, port), bridge_key)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="Local JSON config (never commit it)")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    host = str(config.get("host", "0.0.0.0"))
    port = int(config.get("port", 8765))
    key = str(config["bridge_key"])
    server = create_server(host, port, key)
    print(f"Arena direct bridge listening on {host}:{server.server_address[1]}", flush=True)
    if config.get("public_base_url"):
        print(f"Windows RelayUrl: {config['public_base_url']}", flush=True)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
