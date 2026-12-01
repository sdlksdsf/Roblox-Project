from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "tools" / "generate_direct_launcher.py"
SPEC = importlib.util.spec_from_file_location("generate_direct_launcher", MODULE_PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class LauncherGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.original = subprocess.check_output(["git", "show", "origin/main:ARENA_CONNECT (1).bat"])
        cls.public_url = "https://direct-test.example/roblox-mcp"
        cls.bridge_key = "test-only-bridge-key-0123456789abcdef"
        cls.local_key = "test-only-local-key-abcdef0123456789"
        cls.rendered = module.render_launcher(cls.original, cls.public_url, cls.bridge_key, cls.local_key, 8766)
        cls.payload = module.decode_payload(cls.rendered)

    def test_v4_removes_all_windows_public_relay_calls(self) -> None:
        self.assertNotIn("Invoke-RestMethod", self.payload)
        self.assertNotIn("action=poll", self.payload)
        self.assertNotIn("action=register", self.payload)
        self.assertNotIn("supabase.co", self.payload.lower())
        self.assertIn("localhost-page-plus-authenticated-relay", self.payload)
        self.assertIn("http://127.0.0.1:$LocalPort/", self.payload)
        self.assertIn('$bridgePageUrl = "$localOrigin/bridge"', self.payload)

    def test_v4_embeds_the_expected_direct_and_local_credentials(self) -> None:
        relay = re.search(r'\$RelayUrl\s*=\s*"([^"]+)"', self.payload)
        bridge = re.search(r'\$BridgeKey\s*=\s*"([^"]+)"', self.payload)
        local = re.search(r'\$LocalKey\s*=\s*"([^"]+)"', self.payload)
        self.assertEqual(relay.group(1), self.public_url)
        self.assertEqual(bridge.group(1), self.bridge_key)
        self.assertEqual(local.group(1), self.local_key)
        self.assertIn('$PIPELINE_VERSION = "4.0.0"', self.payload)
        self.assertNotIn("$sp.StandardInputEncoding", self.payload)
        self.assertNotIn("$sp.StandardOutputEncoding", self.payload)
        self.assertIn("$script:studioInput = $proc.StandardInput.BaseStream", self.payload)
        self.assertIn("System.IO.StreamReader($proc.StandardOutput.BaseStream, $utf8NoBom)", self.payload)
        self.assertIn("[System.Text.Encoding]::UTF8.GetBytes($Json + \"`n\")", self.payload)
        self.assertIn("$inputStream.Write($jsonBytes, 0, $jsonBytes.Length)", self.payload)
        self.assertIn("New-Object System.Text.UTF8Encoding($false)", self.payload)
        self.assertIn("build 4.0.0", self.rendered.decode("utf-8"))
        self.assertIn("arena_direct_local.ps1", self.rendered.decode("utf-8"))

    def test_v4_reports_connected_only_after_browser_confirmation(self) -> None:
        status_position = self.payload.index('$statusBody.state -eq "registered"')
        connected_position = self.payload.index("CONNECTED TO ARENA")
        self.assertGreater(connected_position, status_position)
        self.assertNotIn('Write-Host "  Connected to Arena."', self.payload)
        self.assertIn('Headers["X-Arena-Local-Key"]', self.payload)
        self.assertIn('if ($origin -ne $relayOrigin -and $origin -ne $localOrigin)', self.payload)
        self.assertIn("Access-Control-Allow-Private-Network", self.payload)

    def test_v4_embeds_secret_free_local_browser_assets(self) -> None:
        import base64

        html64 = re.search(r"\$BridgeHtmlBase64 = '([^']+)'", self.payload).group(1)
        js64 = re.search(r"\$BridgeJsBase64 = '([^']+)'", self.payload).group(1)
        html = base64.b64decode(html64, validate=True).decode("utf-8")
        script = base64.b64decode(js64, validate=True).decode("utf-8")
        self.assertEqual(html, (MODULE_PATH.parent / "arena_direct_bridge.html").read_bytes().decode("utf-8"))
        self.assertEqual(script, (MODULE_PATH.parent / "arena_direct_bridge.js").read_bytes().decode("utf-8"))
        self.assertIn('/bridge-config.js', html)
        self.assertIn("relayOrigin", script)
        self.assertNotIn(self.bridge_key, html + script)
        self.assertNotIn(self.local_key, html + script)
        self.assertIn('if ($request.HttpMethod -eq "GET" -and $path -eq "/bridge.js")', self.payload)

    def test_generated_payload_round_trips_through_batch_markers(self) -> None:
        decoded = module.decode_payload(self.rendered)
        self.assertEqual(decoded, self.payload)
        self.assertGreater(len(self.rendered), 30000)
        text = self.rendered.decode("utf-8")
        self.assertEqual(sum(line.strip() == "-----BEGIN-----" for line in text.splitlines()), 1)
        self.assertEqual(sum(line.strip() == "-----END-----" for line in text.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
