# Roblox Project

Research-backed pre-production workspace for an original Roblox game.

## Project documents

- **[Roblox Development Playbook](docs/ROBLOX_PLAYBOOK.md)** — current discovery research, concept filters, first-session design, core loops, UI/SFX, retention, monetization, analytics, engineering standards, and production gates.
- **[Research Log](docs/RESEARCH_LOG.md)** — sources actually consulted, evidence limits, outdated-advice warnings, and remaining research.
- **[Direct Studio Pipeline](docs/DIRECT_PIPELINE.md)** — new no-Supabase server, generated Windows launcher, verification results, and switch instructions.
- **[Studio Pipeline Status](docs/STUDIO_PIPELINE.md)** — legacy connector architecture and verified live Studio state.

## Current status

- Research baseline completed on **2026-12-01**.
- No game concept has been selected and no gameplay source exists in this repository yet.
- **Roblox Studio connection verified:** `ARENA_CONNECT (1).bat` was inspected on `origin/main`, and live read-only MCP calls succeeded through the user's running Windows bridge.
- **No-Supabase v4 bridge:** the real Windows launcher and real Chrome passed localhost UI, authentication, registration, and end-to-end MCP round-trip checks against an isolated mock. Live Roblox verification now requires `ARENA_DIRECT_CONNECT_v4.bat` plus its automatically opened `127.0.0.1:8766/bridge` tab; see the direct pipeline guide.
- The open place is in Edit mode; its current Workspace contains a baseplate, spawn, effects, and two UI packs as documented in the pipeline report.
- No place has been modified, run, saved, or published by this agent.

## Working rule

Prove one enjoyable core loop with unfamiliar players before adding feature breadth or scaling acquisition. Separate current Roblox documentation from practitioner anecdotes and internal design hypotheses; never present invented metric targets as algorithm facts.
