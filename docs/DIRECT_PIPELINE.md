# Direct Roblox Studio Pipeline — No Supabase

**Current transport:** v4.0.0
**Real Windows + real Chrome validation:** passed on 2026-12-01
**Live Roblox Studio round trip through v4:** pending the user running v4 on the Windows PC

## Architecture

```text
Arena agent
   │ authenticated localhost HTTP
   ▼
arena_direct_server.py in the Arena workspace
   │ authenticated HTTPS requests from the user's browser
   ▼
http://127.0.0.1:8766/bridge on the user's Windows PC
   │ same-origin, authenticated, origin-restricted localhost HTTP
   ▼
ARENA_DIRECT_CONNECT_v4.bat → arena_direct_local.ps1
   │ JSON-RPC over stdin/stdout
   ▼
Roblox's own mcp.bat → Roblox Studio Edit DataModel
```

There is no Supabase database, Edge Function, or third-party relay in this path. PowerShell makes **no public relay requests**. The launcher serves the browser UI from localhost, and that browser page handles Arena registration/polling. This avoids the public-HTTPS-to-loopback browser security boundary that stopped v3.

Queued requests/replies remain in memory in the workspace server and disappear when it restarts.

## Root causes and my earlier mistakes

### Original 2.2.0 launcher

1. **False connection claim:** it printed `Connected to Arena` before registration. Registration only happened after three failed polls.
2. **Unreachable transport:** Windows 403 responses did not appear in the direct server log, showing rejection before the request reached the bridge. Later 502 responses came from the gateway/upstream path. Retrying could not fix this.
3. **Insufficient test:** the first mock registered explicitly instead of executing the exact startup path, masking the false-success behavior.
4. **Poor diagnostics:** the HTTP wrapper discarded response bodies and produced generic 403/502 retry loops.
5. **Windows stdio compatibility:** the real Windows mock exposed an initial BOM on the process wrapper's first stdin line. Roblox had tolerated it. The launcher now writes JSON as explicit UTF-8 bytes and the isolated mock matches Roblox's demonstrated BOM tolerance.

### Superseded v3 design

6. **Current Chrome blocked public-preview access to localhost.** A real-Chromium reproduction returned: `Permission was denied for this request to access the loopback address space`. No request reached the Windows listener. Current Chrome uses Local Network Access permission; older Private Network Access response headers do not remove that requirement. See [Chrome's Local Network Access guidance](https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access).
7. **My v3 browser validation was inadequate.** Node controller tests and PowerShell CORS checks could pass while a real current browser still blocked the request before localhost. A protocol test is not a browser-security test.
8. **A noncompliant empty response caused another test failure.** The relay initially wrote JSON bytes on HTTP 204 responses. It now sends `Content-Length: 0` and no body.
9. **The new Chrome test harness needed exact HTTP forwarding.** CDP POST bodies require preservation, and the test-only forwarder must send bounded `Content-Length` requests because the relay deliberately rejects chunked bodies. These were harness bugs, not Studio failures.

The defective first Drive launcher is named `OUTDATED_ARENA_DIRECT_CONNECT.bat`. The v3 launcher is superseded by v4.

## v4 fixes

- The launcher serves secret-free HTML, JavaScript, and runtime origin configuration at `http://127.0.0.1:8766/bridge`.
- Launcher API calls are same-origin, avoiding the public-to-loopback LNA boundary.
- The local page contacts Arena's HTTPS relay directly; Windows PowerShell still makes no public relay requests.
- Local bootstrap accepts only the exact local origin or exact Arena relay origin. Other origins receive 403.
- Subsequent local calls require a separate random localhost key.
- Registration must return `ok=true` before the browser or CMD can report connected.
- Reconnects re-register the same session with bounded backoff.
- Static browser assets contain no bridge key, localhost key, session credential, or Studio content.
- The public `/bridge` preview is now a help/status page pointing to the local UI, not a required transport component.
- MCP requests are written as UTF-8 bytes; responses use an explicit UTF-8 reader.
- The generated PowerShell contains no `Invoke-RestMethod`, `action=poll`, or `action=register` public-poller path.

## Verification evidence

Local and CI suites cover **10 Python tests and 4 Node controller tests**. The real Windows GitHub Actions runner also passed:

- Windows PowerShell parser validation.
- Direct mock MCP stdio initialization and launcher handshake.
- Secret-free launcher-served HTML, JavaScript, and runtime configuration.
- Exact loopback-origin bootstrap, CORS behavior, wrong-origin rejection, and local-key authentication.
- Confirmed registration before online status.
- Four protocol-level Windows MCP round trips: `relay_diagnose`, `list_roblox_studios`, `get_studio_state`, and `execute_luau`.
- **Real Chrome loading the actual launcher-served local UI with no LNA/security bypass.**
- **Real Chrome completing an end-to-end Arena → relay → launcher → Studio MCP → Arena response.**

Passing run: https://github.com/sdlksdsf/Roblox-Project/actions/runs/46696206909
Passing check run: `142817328380` — `ALL WINDOWS V4 INTEGRATION CHECKS PASSED`

The validated local launcher is **81,039 bytes**, SHA-256:

`fb01c0f7da9cd98d8286b65d3daa4b239c4cf60c3e3e0b2e1f8e463bfafed857`

**Evidence limit:** this proves the real Windows launcher, real Chrome transport, and protocol with an isolated mock MCP. It does not replace the final live check against the user's actual Roblox Studio.

## Required operating procedure

1. Close every old **ARENA PIPELINE / ARENA DIRECT v3** CMD window.
2. Keep Roblox Studio open in **Edit** mode with **Enable Studio as MCP server** enabled.
3. Download and run **`ARENA_DIRECT_CONNECT_v4.bat`** from the user's private Google Drive.
4. Leave the new CMD open. It extracts `arena_direct_local.ps1` and attempts to open:
   `http://127.0.0.1:8766/bridge`
5. If the page does not open, enter that exact localhost URL in Chrome or Edge **on the same Windows PC**. Do not substitute a remote/browser-hosted preview for the local page.
6. Keep both the CMD and localhost browser tab open. The page must show **CONNECTED** and CMD must print **Arena registration CONFIRMED** before Studio calls are attempted.
7. The public Arena `/bridge` preview can provide the **Open local bridge** link, but it is optional.

Closing the browser tab pauses Arena communication. Closing CMD stops the local Studio bridge. Neither action saves, publishes, or modifies the place by itself.

## Agent usage

From the repository root:

```bash
python3 tools/arena_direct_client.py status
python3 tools/arena_direct_client.py call relay_diagnose '{}'
python3 tools/arena_direct_client.py call list_roblox_studios '{}'
python3 tools/arena_direct_client.py call search_game_tree '{"path":"Workspace","max_depth":1,"datamodel_type":"Edit"}'
```

For large results such as viewport captures, use `--output .arena/direct-bridge/result.json` so terminal truncation does not destroy the response.

The workspace server runs on `0.0.0.0:8765`; its local client uses `127.0.0.1:8765`. The Windows local service and browser UI use `127.0.0.1:8766`.

## Source and generated files

Tracked, secret-free implementation:

- `tools/arena_direct_server.py`
- `tools/arena_direct_client.py`
- `tools/arena_direct_bridge.html`
- `tools/arena_direct_bridge.js`
- `tools/arena_direct_bridge_config.js`
- `tools/generate_direct_launcher.py`
- `tests/test_arena_direct_server.py`
- `tests/test_direct_bridge_js.cjs`
- `tests/test_generate_direct_launcher.py`
- `tests/windows_v4_integration.py`
- `tests/windows_browser_bridge.cjs`
- `.github/workflows/validate-direct-studio-bridge.yml`

Generated locally and ignored by Git:

- `.arena/direct-bridge/config.json`
- `.arena/direct-bridge/ARENA_DIRECT_CONNECT_v4.bat`

The config and launcher contain independent bridge/localhost keys and must remain private.

## Roblox Open Cloud is separate

The direct Studio bridge does not use the Roblox API key pasted in chat. That credential was not copied into the server, launcher, repository, Drive file, or command line. Because it was exposed in chat, rotate it in Creator Hub and configure the replacement locally without sending it again.

Open Cloud can complement Studio MCP for documented, scoped cloud operations. It cannot replace live DataModel editing, viewport capture, or Studio playtesting. Publishing, overwriting live assets/configuration, and other irreversible operations require separate explicit approval.

## Live acceptance checklist

After the real v4 CMD and localhost tab show connected:

1. Confirm `agent-status` becomes online through browser polling.
2. Call `relay_diagnose`; require version `4.0.0`, transport `localhost-page-plus-authenticated-relay`, confirmed registration, and `studio_mcp=true`.
3. List Studios and verify the intended place in Edit mode.
4. Read the game tree and console output.
5. Capture the viewport to a local output file without truncation.
6. Make one small reversible test edit with approval and read it back.
7. Start/stop a playtest with approval and inspect console output.
8. Test Creator Store search/insert only with reviewed asset IDs.
9. Test save/publish/Open Cloud operations separately with explicit approval and rollback.
