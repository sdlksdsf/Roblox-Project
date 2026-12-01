#!/usr/bin/env python3
"""Call the direct in-workspace Roblox MCP bridge without external services."""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_CONFIG = Path(".arena/direct-bridge/config.json")


class DirectClient:
    def __init__(self, config_path: Path):
        config = json.loads(config_path.read_text(encoding="utf-8"))
        port = int(config.get("port", 8765))
        self.base_url = f"http://127.0.0.1:{port}/roblox-mcp"
        self.key = str(config["bridge_key"])

    def request(self, method: str, action: str, body: Any = None, query: str = "") -> Any:
        separator = "&" if query else ""
        url = f"{self.base_url}?action={action}{separator}{query}"
        data = None
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "X-Bridge-Key": self.key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=35) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Bridge HTTP {error.code}: {detail}") from error
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw

    def status(self) -> dict[str, Any]:
        return self.request("GET", "agent-status")

    def active_session(self) -> str:
        status = self.status()
        sessions = status.get("recent_sessions") or []
        if status.get("online") and sessions:
            return str(sessions[0]["session_id"])
        raise RuntimeError(
            "No online direct Windows bridge. Run ARENA_DIRECT_CONNECT.bat on the Windows PC and leave CMD open."
        )

    def call(self, tool: str, arguments: dict[str, Any], session: str, timeout: float) -> dict[str, Any]:
        enqueued = self.request(
            "POST",
            "agent-enqueue",
            {
                "session_id": session,
                "method": "tools/call",
                "params": {"name": tool, "arguments": arguments},
            },
        )
        rpc_id = int(enqueued["rpc_id"])
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            remaining = min(25.0, max(0.1, deadline - time.monotonic()))
            result = self.request("GET", "agent-wait-reply", query=f"rpc_id={rpc_id}&timeout={remaining:.2f}")
            if result.get("ready"):
                return result
        raise TimeoutError(f"Studio did not answer {tool!r} within {timeout:g} seconds")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="Show direct bridge sessions")
    call = subparsers.add_parser("call", help="Call one Studio MCP tool")
    call.add_argument("tool")
    call.add_argument("arguments", nargs="?", default="{}", help="JSON object")
    call.add_argument("--session", help="Explicit direct session ID; default: latest online")
    call.add_argument("--timeout", type=float, default=130.0)
    call.add_argument("--output", type=Path, help="Write full JSON result to this file")
    args = parser.parse_args()

    client = DirectClient(args.config)
    if args.command == "status":
        result = client.status()
    else:
        arguments = json.loads(args.arguments)
        if not isinstance(arguments, dict):
            parser.error("Tool arguments must be a JSON object")
        session = args.session or client.active_session()
        result = client.call(args.tool, arguments, session, args.timeout)

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if getattr(args, "output", None):
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Wrote result to {args.output}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
