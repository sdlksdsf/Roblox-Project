"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { ArenaDirectController } = require("../tools/arena_direct_bridge.js");

function harness(overrides = {}) {
  const events = [];
  const localCalls = [];
  const relayCalls = [];
  const telemetryEvents = [];
  const registration = {
    session_id: "windows-v3-session",
    machine: "PowerShell-Local-v3",
    launcher: "arena_direct_local.ps1",
    init_raw: "{}",
    tools_raw: "{}",
    studios_raw: "{}",
  };
  const local = async (path, options = {}) => {
    localCalls.push({ path, options });
    if (path === "/bootstrap") {
      return {
        ok: true,
        bridge_key: "test-bridge-key-not-a-real-secret",
        local_key: "test-local-key-not-a-real-secret",
        session_id: "windows-v3-session",
        studio_id: "studio-test",
        studio_mcp: true,
        registration,
      };
    }
    if (path === "/status") return { ok: true, studio_id: "studio-test", studio_mcp: true, tool_count: 18 };
    if (path === "/call") return { ok: true, text: '{"version":"3.0.0"}', studio_id: "studio-test" };
    throw new Error(`Unexpected local path ${path}`);
  };
  const relay = async (action, options = {}) => {
    relayCalls.push({ action, options });
    if (overrides.relay) return overrides.relay(action, options, relayCalls.length);
    if (action === "register") return { ok: true, tool_count: 18 };
    if (action === "poll") return { messages: [] };
    if (action === "from-studio") return { ok: true };
    throw new Error(`Unexpected relay action ${action}`);
  };
  const controller = new ArenaDirectController({
    local,
    relay,
    log: (message) => events.push(message),
    telemetry: async (event, message) => telemetryEvents.push({ event, message }),
    sleep: async () => {},
  });
  return { controller, events, localCalls, relayCalls, registration, telemetryEvents };
}

test("v4 bootstraps Windows and confirms registration before polling", async () => {
  const h = harness();
  await h.controller.bootstrap();
  assert.equal(h.controller.registered, true);
  assert.equal(h.relayCalls[0].action, "register");
  assert.equal(h.relayCalls.some((call) => call.action === "poll"), false);
  assert.equal(h.relayCalls[0].options.body.session_id, "windows-v3-session");
  assert.equal(h.localCalls[0].path, "/bootstrap");
  assert.equal(h.localCalls[1].path, "/status");
  assert.equal(h.localCalls[1].options.key, "test-local-key-not-a-real-secret");
  assert.equal(h.localCalls[1].options.body.state, "registered");
  assert.deepEqual(h.telemetryEvents.map((entry) => entry.event), [
    "local-bootstrap-start", "local-bootstrap-ok", "relay-register-start", "relay-register-ok",
  ]);
});

test("v4 forwards an exact MCP request and returns the JSON-RPC reply", async () => {
  const request = {
    jsonrpc: "2.0",
    id: 424242,
    method: "tools/call",
    params: { name: "relay_diagnose", arguments: { detail: true } },
  };
  const h = harness({
    relay: async (action) => {
      if (action === "register") return { ok: true, tool_count: 18 };
      if (action === "poll") return { messages: [JSON.stringify(request)] };
      if (action === "from-studio") return { ok: true };
      throw new Error(`Unexpected ${action}`);
    },
  });
  await h.controller.bootstrap();
  await h.controller.pollOnce();
  const call = h.localCalls.find((entry) => entry.path === "/call");
  assert.deepEqual(call.options.body, { name: "relay_diagnose", arguments: { detail: true } });
  const reply = h.relayCalls.find((entry) => entry.action === "from-studio");
  const rpc = JSON.parse(reply.options.rawBody);
  assert.equal(rpc.id, 424242);
  assert.equal(rpc.result.content[0].text, '{"version":"3.0.0"}');
  assert.equal(reply.options.session, "windows-v3-session");
});

test("v4 re-registers the same session after three transport failures", async () => {
  const h = harness();
  await h.controller.bootstrap();
  const registrationsBefore = h.relayCalls.filter((call) => call.action === "register").length;
  await h.controller.handleError(new Error("gateway one"));
  await h.controller.handleError(new Error("gateway two"));
  await h.controller.handleError(new Error("gateway three"));
  const registrationsAfter = h.relayCalls.filter((call) => call.action === "register").length;
  assert.equal(registrationsBefore, 1);
  assert.equal(registrationsAfter, 2);
  assert.equal(h.controller.registered, true);
  assert.equal(h.controller.consecutiveErrors, 0);
});

test("v4 turns a local tool failure into a JSON-RPC result instead of dropping it", async () => {
  const request = { jsonrpc: "2.0", id: 99, method: "tools/call", params: { name: "screen_capture", arguments: {} } };
  const h = harness();
  await h.controller.bootstrap();
  h.controller.local = async (path) => {
    if (path === "/call") throw new Error("localhost disconnected");
    throw new Error(`Unexpected ${path}`);
  };
  await h.controller.processMessage(JSON.stringify(request));
  const reply = h.relayCalls.find((entry) => entry.action === "from-studio");
  const rpc = JSON.parse(reply.options.rawBody);
  assert.equal(rpc.id, 99);
  assert.match(rpc.result.content[0].text, /localhost disconnected/);
});
