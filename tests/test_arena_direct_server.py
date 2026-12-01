from __future__ import annotations

import http.client
import importlib.util
import json
import sys
import threading
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "tools" / "arena_direct_server.py"
SPEC = importlib.util.spec_from_file_location("arena_direct_server", MODULE_PATH)
assert SPEC and SPEC.loader
bridge_module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = bridge_module
SPEC.loader.exec_module(bridge_module)


class DirectBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.key = "test-only-direct-bridge-key-0123456789abcdef"
        cls.server = bridge_module.create_server("127.0.0.1", 0, cls.key)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def request(self, method: str, path: str, body=None, authorized: bool = True):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"}
        if authorized:
            headers["X-Bridge-Key"] = self.key
        data = None if body is None else (
            body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        )
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        content_type = response.getheader("Content-Type", "")
        connection.close()
        parsed = json.loads(raw) if "json" in content_type else raw.decode("utf-8")
        return response.status, parsed

    def test_public_health_and_authentication(self) -> None:
        status, body = self.request("GET", "/healthz", authorized=False)
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        status, _ = self.request("GET", "/roblox-mcp?action=agent-status", authorized=False)
        self.assertEqual(status, 403)

        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request("OPTIONS", "/roblox-mcp?action=poll", headers={"Origin": "http://127.0.0.1:8766"})
        response = connection.getresponse()
        self.assertEqual(response.status, 204)
        self.assertEqual(response.getheader("Content-Length"), "0")
        self.assertEqual(response.getheader("Access-Control-Allow-Origin"), "*")
        self.assertEqual(response.read(), b"")
        connection.close()

        status, result = self.request("POST", "/roblox-mcp?action=register", {})
        self.assertEqual(status, 400)
        self.assertIn("session_id", result["error"])

    def test_bridge_page_and_script_are_public_but_contain_no_credentials(self) -> None:
        status, page = self.request("GET", "/bridge", authorized=False)
        self.assertEqual(status, 200)
        self.assertIn("Direct Studio Bridge", page)
        self.assertIn("Keep both open", page)
        self.assertNotIn(self.key, page)
        status, script = self.request("GET", "/bridge.js", authorized=False)
        self.assertEqual(status, 200)
        self.assertIn("class ArenaDirectController", script)
        self.assertNotIn(self.key, script)
        status, config = self.request("GET", "/bridge-config.js", authorized=False)
        self.assertEqual(status, 200)
        self.assertIn("relayOrigin: window.location.origin", config)
        self.assertIn('localOrigin: "http://127.0.0.1:8766"', config)
        self.assertNotIn(self.key, config)
        status, _ = self.request("GET", "/roblox-mcp?action=agent-status", authorized=False)
        self.assertEqual(status, 403)

    def test_browser_telemetry_is_available_before_bootstrap_and_redacts_key(self) -> None:
        status, result = self.request(
            "POST",
            "/bridge-telemetry",
            {"event": "page-loaded", "message": f"test marker {self.key}"},
            authorized=False,
        )
        self.assertEqual(status, 200)
        self.assertTrue(result["ok"])
        status, current = self.request("GET", "/roblox-mcp?action=agent-status")
        self.assertEqual(status, 200)
        event = current["bridge_events"][-1]
        self.assertEqual(event["event"], "page-loaded")
        self.assertNotIn(self.key, event["message"])
        self.assertIn("[redacted]", event["message"])
        status, _ = self.request(
            "POST", "/bridge-telemetry", {"event": "invalid", "message": "x"}, authorized=False
        )
        self.assertEqual(status, 400)

    def test_full_windows_and_agent_round_trip(self) -> None:
        session = "unit-test-windows-session"
        registration = {
            "session_id": session,
            "machine": "UnitTestWindows",
            "launcher": "test-launcher.ps1",
            "init_raw": json.dumps({"result": {"serverInfo": {"name": "test", "version": "1"}}}),
            "tools_raw": json.dumps({"result": {"tools": [{"name": "relay_diagnose"}]}}),
            "studios_raw": json.dumps(
                {"result": {"structuredContent": {"studios": [{"studio_id": "studio-test"}]}}}
            ),
        }
        status, registered = self.request(
            "POST", "/roblox-mcp?action=register", registration
        )
        self.assertEqual(status, 200)
        self.assertEqual(registered["tool_count"], 1)

        status, current = self.request("GET", "/roblox-mcp?action=agent-status")
        self.assertEqual(status, 200)
        self.assertTrue(current["online"])
        self.assertEqual(current["latest_session"]["session_id"], session)

        outbound = {
            "session_id": session,
            "rpc_id": 987654,
            "method": "tools/call",
            "params": {"name": "relay_diagnose", "arguments": {}},
        }
        status, enqueued = self.request(
            "POST", "/roblox-mcp?action=agent-enqueue", outbound
        )
        self.assertEqual(status, 200)
        self.assertEqual(enqueued["rpc_id"], 987654)

        status, polled = self.request(
            "GET", f"/roblox-mcp?action=poll&session={session}&timeout=0"
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(polled["messages"]), 1)
        request_payload = json.loads(polled["messages"][0])
        self.assertEqual(request_payload["params"]["name"], "relay_diagnose")

        reply = {
            "jsonrpc": "2.0",
            "id": 987654,
            "result": {"content": [{"type": "text", "text": '{"ok":true}'}]},
        }
        status, accepted = self.request(
            "POST",
            f"/roblox-mcp?action=from-studio&session={session}",
            json.dumps(reply).encode("utf-8"),
        )
        self.assertEqual(status, 200)
        self.assertTrue(accepted["ok"])

        status, waiting = self.request(
            "GET", "/roblox-mcp?action=agent-wait-reply&rpc_id=987654&timeout=0"
        )
        self.assertEqual(status, 200)
        self.assertTrue(waiting["ready"])
        self.assertEqual(waiting["response"], reply)

        status, waiting = self.request(
            "GET", "/roblox-mcp?action=agent-wait-reply&rpc_id=987654&timeout=0"
        )
        self.assertEqual(status, 200)
        self.assertFalse(waiting["ready"])

    def test_wildcard_is_claimed_by_polling_session(self) -> None:
        session = "unit-test-wildcard-session"
        self.request(
            "POST",
            "/roblox-mcp?action=register",
            {"session_id": session, "init_raw": "{}", "tools_raw": "{}", "studios_raw": ""},
        )
        self.request(
            "POST",
            "/roblox-mcp?action=agent-enqueue",
            {"session_id": "*", "rpc_id": 112233, "method": "tools/call", "params": {}},
        )
        _, polled = self.request(
            "GET", f"/roblox-mcp?action=poll&session={session}&timeout=0"
        )
        self.assertEqual(len(polled["messages"]), 1)
        _, polled_again = self.request(
            "GET", f"/roblox-mcp?action=poll&session={session}&timeout=0"
        )
        self.assertEqual(polled_again["messages"], [])


if __name__ == "__main__":
    unittest.main()
