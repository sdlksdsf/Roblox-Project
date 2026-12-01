"use strict";

/**
 * Browser side of the direct Studio bridge.
 *
 * The Windows launcher only serves authenticated localhost requests. This page
 * uses Arena's working preview connection to reach the in-workspace relay. No
 * Supabase or other external relay is involved.
 */
class ArenaDirectController {
  constructor({ relay, local, log = () => {}, onState = () => {}, telemetry = null, sleep = null }) {
    this.relay = relay;
    this.local = local;
    this.log = log;
    this.onState = onState;
    this.telemetry = telemetry || (async () => {});
    this.sleep = sleep || ((ms) => new Promise((resolve) => setTimeout(resolve, ms)));
    this.bridgeKey = "";
    this.localKey = "";
    this.sessionId = "";
    this.registration = null;
    this.registered = false;
    this.stopped = false;
    this.consecutiveErrors = 0;
  }

  async bootstrap() {
    this.onState({ phase: "local", message: "Contacting the Windows launcher on localhost…" });
    void this.telemetry("local-bootstrap-start", "Contacting the Windows loopback listener");
    const boot = await this.local("/bootstrap", {
      method: "POST",
      body: { client: "arena-direct-browser", version: "4.0.0" },
      timeout: 20,
    });
    if (!boot || boot.ok !== true) {
      throw new Error((boot && boot.error) || "The Windows launcher rejected bootstrap");
    }
    for (const field of ["bridge_key", "local_key", "session_id", "registration"]) {
      if (!boot[field]) throw new Error(`Windows bootstrap is missing ${field}`);
    }
    void this.telemetry("local-bootstrap-ok", `Windows responded; studio_mcp=${Boolean(boot.studio_mcp)}`);
    this.bridgeKey = String(boot.bridge_key);
    this.localKey = String(boot.local_key);
    this.sessionId = String(boot.session_id);
    this.registration = boot.registration;
    this.onState({
      phase: "registering",
      sessionId: this.sessionId,
      studioId: boot.studio_id || "Waiting for Studio",
      studioMcp: Boolean(boot.studio_mcp),
      message: "Windows found. Registering with Arena…",
    });
    await this.register();
  }

  async register() {
    if (!this.registration) throw new Error("Cannot register before Windows bootstrap");
    void this.telemetry("relay-register-start", "Local bootstrap succeeded; contacting Arena relay");
    const result = await this.relay("register", {
      method: "POST",
      key: this.bridgeKey,
      body: this.registration,
      timeout: 25,
    });
    if (!result || result.ok !== true) {
      throw new Error((result && result.error) || "Arena registration was not confirmed");
    }
    this.registered = true;
    this.consecutiveErrors = 0;
    void this.telemetry("relay-register-ok", `Arena confirmed ${Number(result.tool_count || 0)} tools`);
    const status = await this.local("/status", {
      method: "POST",
      key: this.localKey,
      body: { state: "registered", session_id: this.sessionId },
      timeout: 15,
    });
    this.onState({
      phase: "online",
      sessionId: this.sessionId,
      studioId: status.studio_id || "Studio MCP connected",
      studioMcp: Boolean(status.studio_mcp),
      toolCount: Number(status.tool_count || result.tool_count || 0),
      message: "Connected. Arena can now communicate with Studio.",
    });
    this.log(`Arena registration confirmed; ${Number(status.tool_count || result.tool_count || 0)} tools available.`);
  }

  async pollOnce() {
    const poll = await this.relay("poll", {
      key: this.bridgeKey,
      session: this.sessionId,
      timeout: 20,
      requestTimeout: 30,
    });
    const messages = poll && Array.isArray(poll.messages) ? poll.messages : [];
    for (const raw of messages) await this.processMessage(raw);
  }

  async processMessage(raw) {
    let message;
    try {
      message = typeof raw === "string" ? JSON.parse(raw) : raw;
    } catch (error) {
      this.log(`Discarded unreadable relay message: ${error.message}`);
      return;
    }
    if (!message || message.method !== "tools/call") {
      if (message && message.id !== undefined && message.id !== null) {
        await this.sendReply(message.id, '{"ok":true}');
      }
      return;
    }
    const name = String((message.params && message.params.name) || "");
    const args = (message.params && message.params.arguments) || {};
    this.log(`Arena → Studio: ${name || "unknown tool"}`);
    let text;
    try {
      const result = await this.local("/call", {
        method: "POST",
        key: this.localKey,
        body: { name, arguments: args },
        timeout: 145,
      });
      text = typeof result.text === "string" ? result.text : '{"error":"Empty Windows result"}';
      if (result.studio_id) this.onState({ studioId: result.studio_id });
    } catch (error) {
      text = JSON.stringify({ error: `Local Windows bridge: ${error.message}` });
    }
    await this.sendReply(message.id, text);
    this.log(`Studio → Arena: ${name || "unknown tool"} replied.`);
  }

  async sendReply(id, text) {
    await this.relay("from-studio", {
      method: "POST",
      key: this.bridgeKey,
      session: this.sessionId,
      rawBody: JSON.stringify({
        jsonrpc: "2.0",
        id,
        result: { content: [{ type: "text", text: String(text) }] },
      }),
      timeout: 35,
    });
  }

  async handleError(error) {
    this.consecutiveErrors += 1;
    this.registered = false;
    const message = error instanceof Error ? error.message : String(error);
    void this.telemetry("error", message);
    this.onState({ phase: "reconnecting", message: `Reconnecting: ${message}` });
    this.log(`Connection attempt ${this.consecutiveErrors} failed: ${message}`);
    if (this.consecutiveErrors >= 3 && this.registration) {
      this.log("Re-registering the existing Windows session…");
      await this.register();
    }
  }

  async run() {
    while (!this.stopped) {
      try {
        if (!this.registered) await this.bootstrap();
        await this.pollOnce();
        this.consecutiveErrors = 0;
      } catch (error) {
        try {
          await this.handleError(error);
        } catch (nested) {
          this.log(`Recovery is still waiting: ${nested.message || nested}`);
        }
        if (!this.stopped) {
          const delay = Math.min(15000, 1000 * 2 ** Math.min(this.consecutiveErrors, 4));
          await this.sleep(delay);
        }
      }
    }
  }

  stop() {
    this.stopped = true;
  }
}

function browserDelay(timeoutSeconds) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), Math.max(1, timeoutSeconds) * 1000);
  return { signal: controller.signal, done: () => clearTimeout(timer) };
}

async function responseJson(response, label) {
  const raw = await response.text();
  let value;
  try {
    value = raw ? JSON.parse(raw) : {};
  } catch (_error) {
    value = { error: raw.slice(0, 500) || "Empty response" };
  }
  if (!response.ok) {
    throw new Error(`${label} HTTP ${response.status}: ${(value.error || raw).slice(0, 500)}`);
  }
  return value;
}

function createBrowserTransport() {
  const config = window.ARENA_DIRECT_CONFIG || {};
  const localOrigin = config.localOrigin || "http://127.0.0.1:8766";
  const relayOrigin = config.relayOrigin || window.location.origin;
  const local = async (path, options = {}) => {
    const delay = browserDelay(options.timeout || 20);
    try {
      const headers = { Accept: "application/json", "Content-Type": "application/json" };
      if (options.key) headers["X-Arena-Local-Key"] = options.key;
      const response = await fetch(`${localOrigin}${path}`, {
        method: options.method || "GET",
        headers,
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
        cache: "no-store",
        signal: delay.signal,
      });
      return await responseJson(response, "Local bridge");
    } finally {
      delay.done();
    }
  };

  const relay = async (action, options = {}) => {
    const delay = browserDelay(options.requestTimeout || options.timeout || 30);
    try {
      const query = new URLSearchParams({ action });
      if (options.session) query.set("session", options.session);
      if (options.timeout !== undefined && action === "poll") query.set("timeout", String(options.timeout));
      const headers = { Accept: "application/json", "Content-Type": "application/json" };
      if (options.key) headers["X-Bridge-Key"] = options.key;
      const body = options.rawBody !== undefined
        ? options.rawBody
        : options.body !== undefined ? JSON.stringify(options.body) : undefined;
      const response = await fetch(`${relayOrigin}/roblox-mcp?${query}`, {
        method: options.method || "GET",
        headers,
        body,
        cache: "no-store",
        signal: delay.signal,
      });
      return await responseJson(response, "Arena relay");
    } finally {
      delay.done();
    }
  };
  return { local, relay };
}

function startBrowserBridge() {
  const byId = (id) => document.getElementById(id);
  const config = window.ARENA_DIRECT_CONFIG || {};
  const localOrigin = config.localOrigin || "http://127.0.0.1:8766";
  const relayOrigin = config.relayOrigin || window.location.origin;
  const localUrl = `${localOrigin}/bridge`;
  const isLocalPage = ["127.0.0.1", "localhost", "::1"].includes(window.location.hostname);
  const logElement = byId("event-log");
  const log = (message) => {
    const line = document.createElement("div");
    line.className = "event-line";
    line.textContent = `${new Date().toLocaleTimeString()}  ${message}`;
    logElement.prepend(line);
    while (logElement.children.length > 200) logElement.lastChild.remove();
  };
  const onState = (state) => {
    if (state.phase) {
      byId("status-pill").dataset.phase = state.phase;
      byId("status-label").textContent = state.phase === "online" ? "CONNECTED" : state.phase.toUpperCase();
    }
    if (state.message) byId("status-message").textContent = state.message;
    if (state.sessionId) byId("session-id").textContent = state.sessionId;
    if (state.studioId) byId("studio-id").textContent = state.studioId;
    if (state.toolCount !== undefined) byId("tool-count").textContent = String(state.toolCount);
  };
  const telemetry = (event, message) => fetch(`${relayOrigin}/bridge-telemetry`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Accept": "application/json" },
    body: JSON.stringify({ event, message: String(message).slice(0, 450) }),
    cache: "no-store",
  }).catch(() => {});
  byId("clear-log").addEventListener("click", () => { logElement.textContent = ""; });

  if (!isLocalPage) {
    const openLocal = byId("open-local");
    openLocal.hidden = false;
    openLocal.href = localUrl;
    byId("reconnect").textContent = "Open local bridge";
    byId("reconnect").addEventListener("click", () => window.open(localUrl, "_blank", "noopener,noreferrer"));
    onState({
      phase: "local",
      message: "Run the v4 launcher, then open its local bridge page. Public previews cannot reliably access localhost.",
    });
    log("Public preview loaded. Use the v4 localhost page to avoid the browser loopback-permission boundary.");
    void telemetry("page-loaded", `publicOrigin=${window.location.origin}; localUiRequired=true`);
    return;
  }

  byId("reconnect").addEventListener("click", () => window.location.reload());
  const transport = createBrowserTransport();
  const controller = new ArenaDirectController({ ...transport, log, onState, telemetry });
  window.addEventListener("beforeunload", () => controller.stop());
  log("Local v4 bridge started. Contacting the Windows launcher…");
  void telemetry("page-loaded", `localOrigin=${window.location.origin}; relayOrigin=${relayOrigin}`);
  controller.run();
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { ArenaDirectController };
}

if (typeof window !== "undefined" && typeof document !== "undefined") {
  window.addEventListener("DOMContentLoaded", startBrowserBridge);
}
