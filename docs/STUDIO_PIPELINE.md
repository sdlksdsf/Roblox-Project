# Roblox Studio Pipeline Status

**Verified:** 2026-12-01
**Current result:** **Legacy relay verified; direct no-Supabase replacement is running and awaiting the Windows launcher switch.**

> **Latest:** See [DIRECT_PIPELINE.md](DIRECT_PIPELINE.md). Transport v4 passed real Windows + real Chrome integration tests, including an end-to-end MCP response through the launcher-served localhost UI. Use `ARENA_DIRECT_CONNECT_v4.bat` and its `127.0.0.1:8766/bridge` tab. The sections below record the earlier, successful read-only verification through the legacy relay.

## Connector source

The user supplied **`ARENA_CONNECT (1).bat`** on `origin/main` (commit `25a23ba`). It was inspected without switching away from the Arena working branch.

The batch launcher is build **2.2.0** and is self-contained:

1. It extracts an embedded Base64 PowerShell payload to `%LOCALAPPDATA%\ArenaPipeline\arena_pipeline.ps1` on the user's Windows computer.
2. The PowerShell process starts Roblox Studio's own `%LOCALAPPDATA%\Roblox\mcp.bat` child process.
3. It initializes MCP using protocol version `2025-06-18` and discovers the open Studio instance.
4. It registers a session with the Supabase `roblox-mcp` Edge Function and continuously polls that relay for JSON-RPC `tools/call` requests.
5. Replies are posted back through the relay. The relay exposes `agent-status`, `agent-enqueue`, and `agent-wait-reply` for the agent side; the Windows side uses `register`, `poll`, and `from-studio`.

The bridge advertises 18 tools, including Studio listing, tree/instance inspection, script read/write, Luau execution, console output, playtest control, screenshots, place saving, asset operations, and pipeline diagnostics.

**Secret handling:** the existing launcher/relay contains a bridge key. It is intentionally not reproduced in this document or any new project file. Do not print it in chat or create additional copies.

## Transport used from this sandbox

Direct HTTPS from the sandbox to the Supabase relay failed because outbound access is restricted to the sandbox's allowlist. The user's connected Supabase app was available and authorized for the same **voxbridge** project, so the relay's existing database operations were used instead:

- Read `_arena_roblox_mcp_sessions` for registered sessions.
- Insert agent JSON-RPC requests into `_arena_roblox_mcp_queue` with a database-generated RPC ID.
- Read the matching `from_studio` response.
- Mark the consumed response as `consumed = true`, matching the Edge Function's normal behavior.

No database schema or Edge Function code was changed.

### Important operational details

- `last_seen` can look stale while CMD is still running. The current Edge Function updates it on registration and Studio replies, **not on every empty poll**. Use a harmless `relay_diagnose` round trip to determine liveness rather than trusting `agent-status.online` alone.
- Discover the current session every time; do not reuse the ephemeral session ID from an earlier run.
- Prefer an explicit active session for tool calls. The wildcard session was used only for initial liveness discovery.
- `search_game_tree` requires `datamodel_type: "Edit"` in this environment even though the launcher's abbreviated tool schema does not list that argument.
- Queue rows are transport data, not project source. Do not treat old queued replies as current Studio state.

## Successful live verification

The following non-mutating calls completed against the user's active CMD/PowerShell pipeline:

1. **`relay_diagnose`** — confirmed build `2.2.0`, `studio_mcp = true`, the Roblox MCP launcher exists, and 18 advertised tools.
2. **`list_roblox_studios`** — returned one real attached Studio instance in **Edit** mode.
3. **`get_studio_state`** — confirmed the Edit DataModel is available and focused.
4. **`search_game_tree`** — successfully read the live DataModel after specifying `datamodel_type = "Edit"`.
5. **`search_game_tree` on `Workspace`, depth 1** — returned the current place's top-level workspace contents.

### Open place at verification time

- **Name:** `TheFrancisco999's Place: 11292026_1`
- **Place ID:** `137024825713713`
- **Universe ID:** `10779793657`
- **Mode:** Edit
- **Cloud persisted:** true

Top-level `Workspace` contents observed:

- Baseplate with one texture.
- SpawnLocation with one decal.
- Camera and Terrain.
- SunRays, ColorCorrection, Blur, and Bloom effects.
- `Basic_UI_Pack` model.
- `Asprekt_UI_Essentials_Free` model.

This was only a limited workspace inspection, not an audit of every service or script. No gameplay conclusion is drawn from the two UI pack names alone.

## Current safety state

- No instance was created, edited, or deleted in the place.
- No script was written or executed.
- No playtest was started or stopped.
- No place save or publish was requested.
- No asset was inserted.
- Only relay queue writes needed to deliver read-only requests and acknowledge their replies were made.

## Before any future mutation

1. Confirm that this is the intended working place and make a backup/rollback point.
2. Establish the source-of-truth workflow (Studio direct edits versus repository/Rojo files) to avoid overwriting work.
3. Inspect relevant scripts and assets before changing them.
4. Use unique, reversible test changes first and read them back.
5. Never publish or overwrite a live game without explicit approval.
6. Re-run `relay_diagnose` after reconnects rather than assuming the previous session remains active.
