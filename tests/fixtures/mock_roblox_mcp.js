"use strict";

const readline = require("node:readline");
const input = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
const trace = (message) => {
  if (process.env.ARENA_MOCK_MCP_TRACE === "1") console.error(`[mock-mcp] ${message}`);
};
trace(`started pid=${process.pid}`);

function send(value) {
  trace(`sending id=${value.id}`);
  process.stdout.write(`${JSON.stringify(value)}\n`);
}

function textResult(id, value) {
  send({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: typeof value === "string" ? value : JSON.stringify(value) }] } });
}

input.on("line", (line) => {
  trace(`received ${line}`);
  // Roblox's real MCP child accepts the initial BOM emitted by Windows
  // PowerShell's process wrapper. Match that behavior in this mock.
  const normalized = line.replace(/^\uFEFF/, "");
  let request;
  try { request = JSON.parse(normalized); } catch (_error) { return; }
  if (request.id === undefined || request.id === null) return;
  if (request.method === "initialize") {
    send({ jsonrpc: "2.0", id: request.id, result: { protocolVersion: "2025-06-18", capabilities: {}, serverInfo: { name: "MockRobloxStudio", version: "3-test" } } });
    return;
  }
  if (request.method !== "tools/call") {
    send({ jsonrpc: "2.0", id: request.id, error: { code: -32601, message: "Unknown mock method" } });
    return;
  }
  const name = request.params && request.params.name;
  const args = (request.params && request.params.arguments) || {};
  if (name === "list_roblox_studios") {
    textResult(request.id, { studios: [{ id: "mock-windows-studio", name: "Mock Roblox Studio", place_id: 123456, game_id: 7890 }] });
  } else if (name === "get_studio_state") {
    textResult(request.id, { studio_id: "mock-windows-studio", mode: "Edit", datamodel_types: ["Edit"] });
  } else {
    textResult(request.id, { ok: true, mock: true, tool: name, arguments: args });
  }
});

input.on("close", () => trace("stdin closed"));
process.on("exit", (code) => trace(`exit code=${code}`));
