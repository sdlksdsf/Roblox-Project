# Direct Roblox Studio Pipeline — No Supabase

**Current transport:** v3.0.0
**Implemented and Windows-mock verified:** 2026-12-01
**Real Roblox Studio round trip:** Pending the user running v3 and opening the preview bridge tab

## Architecture

```text
Arena agent
   │  authenticated localhost HTTP
   ▼
arena_direct_server.py in the Arena workspace
   │  authenticated requests through Arena's supported LIVE PREVIEW connection
   ▼
/bridge browser tab on the user's Windows PC
   │  authenticated, origin-restricted localhost HTTP only
   ▼
ARENA_DIRECT_CONNECT_v3.bat → arena_direct_local.ps1
   │  JSON-RPC over stdin/stdout
   ▼
Roblox's own mcp.bat → Roblox Studio Edit DataModel
```

There is no Supabase database, Edge Function, or third-party relay in this path. PowerShell makes **no public relay requests**. The browser tab handles Arena registration/polling because Arena's preview gateway is designed for the user's preview browser, not arbitrary outbound Windows clients.

Queued requests/replies remain in memory in the workspace server and disappear when it restarts.

## Bugs found in the superseded launcher

1. **False connection claim:** the 2.2.0 launcher printed `Connected to Arena` before calling its registration function. Registration only happened after three failed polls.
2. **Unreachable transport:** Windows 403 responses did not appear in the direct server log, showing rejection before the request reached the bridge. Later 502 responses came from the gateway/upstream path. Retrying could not fix this.
3. **Insufficient earlier test:** the first mock smoke test registered explicitly instead of executing the exact batch startup path, so it missed the false-success behavior.
4. **Poor diagnostics:** the old HTTP wrapper discarded response bodies and produced an endless generic 403/502 retry loop.
5. **Windows stdio compatibility:** the real Windows mock exposed an initial BOM on the process wrapper's first stdin line. Roblox had tolerated this, but v3 also writes JSON requests as explicit UTF-8 bytes and the mock matches Roblox's BOM tolerance.

The previous Drive launcher was renamed `OUTDATED_ARENA_DIRECT_CONNECT.bat`.

## v3 fixes

- Registration must return `ok=true` before the browser or CMD can report connected.
- The browser tells the local launcher only after confirmed Arena registration.
- Windows networking is limited to `127.0.0.1:8766`.
- Local bootstrap is restricted to the exact Arena preview origin.
- Subsequent local calls require a separate random localhost key.
- Private-network CORS preflight is supported; wrong origins and wrong keys receive 403.
- No credentials appear in the HTML, JavaScript, preview URL, Git, or documentation.
- Reconnects re-register the same session with bounded backoff instead of generic retry spam.
- MCP requests are written as UTF-8 bytes; responses use an explicit UTF-8 reader.
- The old public PowerShell functions `Invoke-RestMethod`, `action=poll`, and `action=register` are absent from the generated payload.

## Verification evidence

Local and CI suites cover 8 Python tests and 4 Node browser-controller tests. The real Windows GitHub Actions run also completed:

- Windows PowerShell parser validation
- Direct mock MCP stdio initialization
- Windows launcher startup and Studio MCP handshake
- Authenticated localhost bootstrap
- Private-network CORS and authentication rejection paths
- Confirmed registration before online status
- Four sustained full round trips: `relay_diagnose`, `list_roblox_studios`, `get_studio_state`, and `execute_luau`

Passing run: https://github.com/sdlksdsf/Roblox-Project/actions/runs/46682510119

The generated Drive file is 45,599 bytes. Its Drive SHA-256 matches the exact locally generated, Windows-tested launcher:

`5fac52f112d5a0e880c2588ea8c1872cf63b36dc213a8336099e66f230138ab4`

**Evidence limit:** this proves the real Windows launcher and protocol with an isolated mock MCP. It does not replace the final live check against the user's actual Roblox Studio.

## Required operating procedure

1. Close every old **ARENA PIPELINE** CMD window, especially the one looping on 403/502.
2. Keep Roblox Studio open in **Edit** mode with **Enable Studio as MCP server** enabled.
3. Download and run **`ARENA_DIRECT_CONNECT_v3.bat`** from the user's private Google Drive.
4. Leave the new CMD open. It uses a separate script name, `arena_direct_local.ps1`, so it does not overwrite the legacy pipeline script.
5. Open **Direct Studio Bridge v3** in the Arena port-8765 LIVE PREVIEW. The launcher also attempts to open:
   `https://8765-iczkuigxpz6zpemgpmbw0.e2b.app/bridge`
6. Keep both the CMD and browser bridge tab open. The page must show **CONNECTED** before Studio calls are attempted.
7. If automatic browser opening is blocked, open the same `/bridge` page through Arena's LIVE PREVIEW rather than using another launcher.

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

The workspace server currently runs on `0.0.0.0:8765`; its local client uses `127.0.0.1:8765`. The Windows local service uses `127.0.0.1:8766`.

## Source and generated files

Tracked, secret-free implementation:

- `tools/arena_direct_server.py`
- `tools/arena_direct_client.py`
- `tools/arena_direct_bridge.html`
- `tools/arena_direct_bridge.js`
- `tools/generate_direct_launcher.py`
- `tests/test_arena_direct_server.py`
- `tests/test_direct_bridge_js.cjs`
- `tests/test_generate_direct_launcher.py`
- `tests/windows_v3_integration.py`
- `.github/workflows/validate-direct-studio-bridge.yml`

Generated locally and ignored by Git:

- `.arena/direct-bridge/config.json`
- `.arena/direct-bridge/ARENA_DIRECT_CONNECT_v3.bat`

The config and launcher contain independent bridge/localhost keys and must remain private.

## Roblox Open Cloud is separate

The direct Studio bridge does not use the Roblox API key pasted in chat. That credential was not copied into the server, launcher, repository, Drive file, or command line. Because it was exposed in chat, rotate it in Creator Hub and configure the replacement locally without sending it again.

Open Cloud can complement Studio MCP for documented, scoped cloud operations. It cannot replace live DataModel editing, viewport capture, or Studio playtesting. Publishing, overwriting live assets/configuration, and other irreversible operations require separate explicit approval.

## Live acceptance checklist

After the real v3 CMD and preview tab show connected:

1. Confirm `agent-status` becomes online through browser polling.
2. Call `relay_diagnose`; require version `3.0.0`, confirmed registration, and `studio_mcp=true`.
3. List Studios and verify the intended place in Edit mode.
4. Read the game tree and console output.
5. Capture the viewport to a local output file without truncation.
6. Make one small reversible test edit with approval and read it back.
7. Start/stop a playtest with approval and inspect console output.
8. Test Creator Store search/insert only with reviewed asset IDs.
9. Test save/publish/Open Cloud operations separately with explicit approval and rollback.
