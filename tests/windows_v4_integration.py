#!/usr/bin/env python3
"""Real-Windows and real-Chrome integration test for v4 with isolated mock MCP.

This never touches a real Roblox installation. The PowerShell child receives an
isolated LOCALAPPDATA containing only the mock mcp.bat. Intended for GitHub
Actions windows-latest with ARENA_RUN_WINDOWS_V4_INTEGRATION=1.
"""

from __future__ import annotations

import importlib.util
import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BRIDGE_KEY = "actions-only-bridge-key-0123456789abcdef"
LOCAL_KEY = "actions-only-local-key-abcdef0123456789"
PUBLIC_ORIGIN = "https://direct-test.example"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request(method: str, url: str, *, body=None, headers=None, timeout=15):
    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode("utf-8"))
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Accept": "application/json", "Content-Type": "application/json", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}, dict(response.headers)
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            value = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            value = {"error": raw}
        return error.code, value, dict(error.headers)


def request_text(method: str, url: str, *, headers=None, timeout=15):
    req = urllib.request.Request(url, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, response.read().decode("utf-8"), dict(response.headers)


def find_chrome() -> str:
    candidates = []
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(variable)
        if base:
            candidates.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
            candidates.append(Path(base) / "Chromium" / "Application" / "chrome.exe")
    for executable in ("chrome.exe", "chrome", "chromium"):
        found = shutil.which(executable)
        if found:
            return found
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise RuntimeError("windows-latest Chrome/Chromium was not found; real-browser validation cannot be skipped")


def stop_tree(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
    else:
        process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def main() -> None:
    if os.name != "nt" or os.environ.get("ARENA_RUN_WINDOWS_V4_INTEGRATION") != "1":
        raise SystemExit("Refusing to run the isolated Windows mock outside its explicit CI test environment")
    if not shutil.which("node") or not shutil.which("powershell.exe"):
        raise RuntimeError("windows-latest Node and Windows PowerShell are required")

    spec = importlib.util.spec_from_file_location("generate_direct_launcher", ROOT / "tools" / "generate_direct_launcher.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    processes: list[subprocess.Popen] = []
    log_handles = []
    browser_lines = []
    temp_manager = tempfile.TemporaryDirectory(prefix="arena-v4-windows-test-", ignore_cleanup_errors=True)
    try:
        with temp_manager as temp_name:
            temp = Path(temp_name)
            direct_port = free_port()
            local_port = free_port()
            original = subprocess.check_output(["git", "show", "origin/main:ARENA_CONNECT (1).bat"], cwd=ROOT)
            rendered = module.render_launcher(
                original, f"{PUBLIC_ORIGIN}/roblox-mcp", BRIDGE_KEY, LOCAL_KEY, local_port
            )
            ps1 = temp / "arena_direct_local.ps1"
            ps1.write_text(module.decode_payload(rendered), encoding="utf-8")

            # First prove Windows PowerShell itself accepts the generated source.
            parsed = subprocess.run(
                [
                    "powershell.exe", "-NoProfile", "-Command",
                    f'$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile("{ps1}",[ref]$null,[ref]$e); '
                    'if($e.Count){$e | ForEach-Object {$_.Message}; exit 1}',
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if parsed.returncode:
                raise RuntimeError(f"PowerShell parser rejected the launcher: {parsed.stdout}\n{parsed.stderr}")
            print("PASS: Windows PowerShell parser accepted the generated v4 source")

            config = {
                "host": "127.0.0.1",
                "port": direct_port,
                "public_base_url": f"{PUBLIC_ORIGIN}/roblox-mcp",
                "bridge_key": BRIDGE_KEY,
                "local_key": LOCAL_KEY,
                "local_port": local_port,
            }
            config_path = temp / "config.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            server_log = (temp / "server.log").open("w+", encoding="utf-8")
            log_handles.append(server_log)
            server = subprocess.Popen(
                [sys.executable, str(ROOT / "tools" / "arena_direct_server.py"), "--config", str(config_path)],
                cwd=ROOT,
                stdout=server_log,
                stderr=subprocess.STDOUT,
            )
            processes.append(server)

            direct_base = f"http://127.0.0.1:{direct_port}/roblox-mcp"
            deadline = time.monotonic() + 20
            while True:
                try:
                    status, _, _ = request("GET", f"http://127.0.0.1:{direct_port}/healthz", timeout=2)
                    if status == 200:
                        break
                except Exception:
                    pass
                if time.monotonic() > deadline:
                    raise RuntimeError("Direct test server did not start")
                time.sleep(0.1)

            mock_appdata = temp / "isolated-local-appdata"
            mock_roblox = mock_appdata / "Roblox"
            mock_roblox.mkdir(parents=True)
            mock_js = (ROOT / "tests" / "fixtures" / "mock_roblox_mcp.js").resolve()
            node = shutil.which("node")
            (mock_roblox / "mcp.bat").write_text(f'@echo off\r\n"{node}" "{mock_js}"\r\n', encoding="utf-8")
            mock_probe = subprocess.run(
                ["cmd.exe", "/c", str(mock_roblox / "mcp.bat")],
                input='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n',
                capture_output=True,
                text=True,
                timeout=15,
            )
            if mock_probe.returncode or '"id":1' not in mock_probe.stdout:
                raise RuntimeError(
                    f"Isolated mock MCP failed its direct probe: code={mock_probe.returncode}\n"
                    f"stdout={mock_probe.stdout}\nstderr={mock_probe.stderr}"
                )
            print("PASS: isolated mock MCP answers a direct stdio initialize request")
            child_env = os.environ.copy()
            child_env["LOCALAPPDATA"] = str(mock_appdata)
            child_env["ARENA_MOCK_MCP_TRACE"] = "1"
            launcher_log = (temp / "launcher.log").open("w+", encoding="utf-8")
            log_handles.append(launcher_log)
            launcher = subprocess.Popen(
                [
                    "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1),
                    "-BridgeOutDir", str(temp), "-NoOpenBrowser",
                ],
                cwd=temp,
                env=child_env,
                stdout=launcher_log,
                stderr=subprocess.STDOUT,
            )
            processes.append(launcher)

            local_base = f"http://127.0.0.1:{local_port}"
            origin = {"Origin": PUBLIC_ORIGIN}
            boot = None
            deadline = time.monotonic() + 60
            last_error = None
            while time.monotonic() < deadline:
                if launcher.poll() is not None:
                    raise RuntimeError(f"Launcher exited early with code {launcher.returncode}")
                try:
                    status, value, _ = request("POST", f"{local_base}/bootstrap", body={}, headers=origin, timeout=2)
                    if status == 200:
                        boot = value
                        break
                    last_error = value
                except Exception as error:  # listener is still starting
                    last_error = str(error)
                time.sleep(0.25)
            if not boot:
                raise RuntimeError(f"Local launcher did not bootstrap: {last_error}")
            assert boot["ok"] and boot["studio_mcp"], boot
            assert boot["bridge_key"] == BRIDGE_KEY and boot["local_key"] == LOCAL_KEY
            assert boot["studio_id"] == "mock-windows-studio", boot
            print("PASS: Windows launcher started, completed mock MCP handshake, and bootstrapped localhost")

            local_origin = f"http://127.0.0.1:{local_port}"
            status, html, html_headers = request_text("GET", f"{local_base}/bridge")
            assert status == 200 and "Direct Studio Bridge" in html, html[:500]
            assert "bridge-config.js" in html and "v4" in html
            assert PUBLIC_ORIGIN in html_headers.get("Content-Security-Policy", ""), html_headers
            status, script, _ = request_text("GET", f"{local_base}/bridge.js")
            assert status == 200 and "class ArenaDirectController" in script
            status, browser_config, _ = request_text("GET", f"{local_base}/bridge-config.js")
            assert status == 200 and PUBLIC_ORIGIN in browser_config and local_origin in browser_config
            assert BRIDGE_KEY not in html + script + browser_config
            assert LOCAL_KEY not in html + script + browser_config
            status, local_boot, _ = request(
                "POST", f"{local_base}/bootstrap", body={}, headers={"Origin": local_origin}, timeout=5
            )
            assert status == 200 and local_boot["session_id"] == boot["session_id"], local_boot
            print("PASS: launcher serves secret-free local UI and accepts its exact loopback origin")

            status, _, headers = request(
                "OPTIONS", f"{local_base}/bootstrap",
                headers={**origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"},
            )
            assert status == 204, status
            assert headers.get("Access-Control-Allow-Origin") == PUBLIC_ORIGIN, headers
            assert headers.get("Access-Control-Allow-Private-Network") == "true", headers
            status, _, local_headers = request(
                "OPTIONS", f"{local_base}/bootstrap",
                headers={"Origin": local_origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"},
            )
            assert status == 204 and local_headers.get("Access-Control-Allow-Origin") == local_origin, local_headers
            status, _, _ = request("POST", f"{local_base}/bootstrap", body={}, headers={"Origin": "https://attacker.invalid"})
            assert status == 403, status
            status, _, _ = request("GET", f"{local_base}/health", headers={**origin, "X-Arena-Local-Key": "wrong-key"})
            assert status == 403, status
            print("PASS: private-network CORS, wrong-origin rejection, and local-key authentication")

            status, registered, _ = request(
                "POST", f"{direct_base}?action=register", body=boot["registration"], headers={"X-Bridge-Key": BRIDGE_KEY}
            )
            assert status == 200 and registered["ok"], registered
            status, local_status, _ = request(
                "POST", f"{local_base}/status", body={"state": "registered", "session_id": boot["session_id"]},
                headers={**origin, "X-Arena-Local-Key": LOCAL_KEY},
            )
            assert status == 200 and local_status["tool_count"] == 18, local_status
            status, online, _ = request("GET", f"{direct_base}?action=agent-status", headers={"X-Bridge-Key": BRIDGE_KEY})
            assert status == 200 and online["online"], online
            print("PASS: confirmed registration precedes online status")

            def round_trip(tool: str, arguments: dict, rpc_id: int):
                status, queued, _ = request(
                    "POST", f"{direct_base}?action=agent-enqueue",
                    body={"session_id": boot["session_id"], "rpc_id": rpc_id, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
                    headers={"X-Bridge-Key": BRIDGE_KEY},
                )
                assert status == 200, queued
                status, polled, _ = request(
                    "GET", f"{direct_base}?action=poll&session={boot['session_id']}&timeout=5",
                    headers={"X-Bridge-Key": BRIDGE_KEY}, timeout=10,
                )
                assert status == 200 and len(polled["messages"]) == 1, polled
                message = json.loads(polled["messages"][0])
                status, called, _ = request(
                    "POST", f"{local_base}/call", body={"name": message["params"]["name"], "arguments": message["params"]["arguments"]},
                    headers={**origin, "X-Arena-Local-Key": LOCAL_KEY}, timeout=20,
                )
                assert status == 200 and called["ok"], called
                reply = {"jsonrpc": "2.0", "id": rpc_id, "result": {"content": [{"type": "text", "text": called["text"]}]}}
                status, _, _ = request(
                    "POST", f"{direct_base}?action=from-studio&session={boot['session_id']}", body=reply,
                    headers={"X-Bridge-Key": BRIDGE_KEY},
                )
                assert status == 200
                status, waiting, _ = request(
                    "GET", f"{direct_base}?action=agent-wait-reply&rpc_id={rpc_id}&timeout=2",
                    headers={"X-Bridge-Key": BRIDGE_KEY},
                )
                assert status == 200 and waiting["ready"], waiting
                return called["text"]

            diagnosis = json.loads(round_trip("relay_diagnose", {}, 910001))
            assert diagnosis["version"] == "4.0.0", diagnosis
            assert diagnosis["transport"] == "localhost-page-plus-authenticated-relay", diagnosis
            studios = json.loads(round_trip("list_roblox_studios", {}, 910002))
            assert studios["studios"][0]["id"] == "mock-windows-studio", studios
            state = json.loads(round_trip("get_studio_state", {"studio_id": "mock-windows-studio"}, 910003))
            assert state["mode"] == "Edit", state
            mock_edit = json.loads(round_trip("execute_luau", {"code": "return 1", "datamodel_type": "Edit"}, 910004))
            assert mock_edit["mock"] and mock_edit["tool"] == "execute_luau", mock_edit
            print("PASS: four sustained Windows MCP round trips (diagnose, list, state, edit-call)")

            chrome_path = find_chrome()
            browser_lines = []
            output_queue = queue.Queue()
            browser = subprocess.Popen(
                [
                    shutil.which("node"), str(ROOT / "tests" / "windows_browser_bridge.cjs"),
                    chrome_path, f"{local_base}/bridge", PUBLIC_ORIGIN, str(direct_port),
                ],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
            )
            processes.append(browser)

            def collect_browser_output():
                assert browser.stdout is not None
                for line in browser.stdout:
                    clean = line.rstrip()
                    browser_lines.append(clean)
                    output_queue.put(clean)

            collector = threading.Thread(target=collect_browser_output, daemon=True)
            collector.start()
            browser_deadline = time.monotonic() + 60
            connected = False
            while time.monotonic() < browser_deadline and not connected:
                if browser.poll() is not None:
                    raise RuntimeError("Real Chrome exited before connection:\n" + "\n".join(browser_lines[-80:]))
                try:
                    line = output_queue.get(timeout=0.5)
                    print(line)
                    connected = line == "BROWSER_CONNECTED"
                except queue.Empty:
                    pass
            if not connected:
                raise RuntimeError("Real Chrome did not confirm connection:\n" + "\n".join(browser_lines[-80:]))
            print("PASS: real Chrome loaded the launcher UI and confirmed Arena registration without LNA bypasses")

            browser_rpc = 920001
            status, queued, _ = request(
                "POST", f"{direct_base}?action=agent-enqueue",
                body={"session_id": boot["session_id"], "rpc_id": browser_rpc, "method": "tools/call", "params": {"name": "get_studio_state", "arguments": {"studio_id": "mock-windows-studio"}}},
                headers={"X-Bridge-Key": BRIDGE_KEY},
            )
            assert status == 200, queued
            status, waiting, _ = request(
                "GET", f"{direct_base}?action=agent-wait-reply&rpc_id={browser_rpc}&timeout=15",
                headers={"X-Bridge-Key": BRIDGE_KEY}, timeout=20,
            )
            assert status == 200 and waiting.get("ready"), {"waiting": waiting, "browser": browser_lines[-80:]}
            browser_text = waiting["response"]["result"]["content"][0]["text"]
            browser_state = json.loads(browser_text)
            assert browser_state["mode"] == "Edit" and browser_state["studio_id"] == "mock-windows-studio", browser_state
            status, online, _ = request("GET", f"{direct_base}?action=agent-status", headers={"X-Bridge-Key": BRIDGE_KEY})
            assert status == 200 and online["online"], online
            print("PASS: real Chrome completed an end-to-end Arena-relay-launcher-Studio MCP round trip")

            print("ALL WINDOWS V4 INTEGRATION CHECKS PASSED")
    except Exception:
        report = ["WINDOWS V4 INTEGRATION FAILED", "", traceback.format_exc()]
        if browser_lines:
            report.append("\n--- real Chrome output (test credentials only) ---\n" + "\n".join(browser_lines[-100:]))
        for handle in log_handles:
            try:
                handle.flush()
                handle.seek(0)
                content = handle.read()
                report.append("\n--- captured test log (test credentials only) ---\n" + content)
                print(report[-1])
            except Exception:
                pass
        report_path = Path(os.environ.get("GITHUB_WORKSPACE", str(ROOT))) / "windows-v4-report.txt"
        report_path.write_text("\n".join(report), encoding="utf-8")
        raise
    else:
        report_path = Path(os.environ.get("GITHUB_WORKSPACE", str(ROOT))) / "windows-v4-report.txt"
        report_path.write_text("ALL WINDOWS V4 INTEGRATION CHECKS PASSED\n", encoding="utf-8")
    finally:
        for process in reversed(processes):
            stop_tree(process)
        for handle in log_handles:
            handle.close()
        temp_manager.cleanup()


if __name__ == "__main__":
    main()
