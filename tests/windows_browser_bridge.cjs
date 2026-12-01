"use strict";

/**
 * Dependency-free real-Chrome/CDP driver for the Windows v4 integration test.
 * It loads the actual launcher-served localhost UI with normal browser security.
 * Only the test-only public relay hostname is intercepted and forwarded to the
 * local authenticated test server; localhost requests are never intercepted.
 */
const fs = require("node:fs");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");
const { spawn } = require("node:child_process");

const [chromePath, localUrl, relayOrigin, directPortText] = process.argv.slice(2);
if (!chromePath || !localUrl || !relayOrigin || !directPortText) {
  throw new Error("Usage: node windows_browser_bridge.cjs <chrome> <local-url> <relay-origin> <direct-port>");
}
const directPort = Number(directPortText);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "arena-v4-chrome-"));
let chrome;
let cdp;
let exiting = false;

function log(message) {
  process.stdout.write(`${message}\n`);
}

async function stop(code = 0) {
  if (exiting) return;
  exiting = true;
  try { if (cdp) await cdp.call("Browser.close"); } catch (_) { /* cleanup */ }
  try { if (chrome && chrome.exitCode === null) chrome.kill(); } catch (_) { /* cleanup */ }
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (_) { /* cleanup */ }
  process.exit(code);
}

class Cdp {
  constructor(socket) {
    this.socket = socket;
    this.nextId = 1;
    this.pending = new Map();
    this.eventHandlers = new Map();
    socket.addEventListener("message", (event) => {
      const message = JSON.parse(String(event.data));
      if (message.id) {
        const pending = this.pending.get(message.id);
        if (!pending) return;
        this.pending.delete(message.id);
        clearTimeout(pending.timer);
        if (message.error) pending.reject(new Error(`${pending.method}: ${message.error.message}`));
        else pending.resolve(message.result || {});
        return;
      }
      const handlers = this.eventHandlers.get(message.method) || [];
      for (const handler of handlers) {
        Promise.resolve(handler(message.params || {}, message.sessionId)).catch((error) => {
          log(`BROWSER_EVENT_ERROR ${error.message}`);
        });
      }
    });
    socket.addEventListener("close", () => {
      for (const pending of this.pending.values()) {
        clearTimeout(pending.timer);
        pending.reject(new Error(`CDP closed during ${pending.method}`));
      }
      this.pending.clear();
      if (!exiting) {
        log("BROWSER_DISCONNECTED");
        process.exitCode = 1;
      }
    });
  }

  static async connect(url) {
    const socket = new WebSocket(url);
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("CDP connection timeout")), 15000);
      socket.addEventListener("open", () => { clearTimeout(timer); resolve(); }, { once: true });
      socket.addEventListener("error", () => { clearTimeout(timer); reject(new Error("CDP connection failed")); }, { once: true });
    });
    return new Cdp(socket);
  }

  on(method, handler) {
    const handlers = this.eventHandlers.get(method) || [];
    handlers.push(handler);
    this.eventHandlers.set(method, handlers);
  }

  call(method, params = {}, sessionId = undefined) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`CDP timeout: ${method}`));
      }, 45000);
      this.pending.set(id, { resolve, reject, timer, method });
      this.socket.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
    });
  }
}

async function forwardRelay(paused, sessionId) {
  const source = paused.request;
  const target = new URL(source.url);
  const headers = { ...source.headers, Host: `127.0.0.1:${directPort}` };
  delete headers["content-length"];
  delete headers["Content-Length"];
  delete headers.connection;
  delete headers.Connection;
  headers.Connection = "close";
  let postData = source.postData;
  const inlineLength = postData === undefined ? -1 : postData.length;
  if (postData === undefined && ["POST", "PUT", "PATCH"].includes(source.method.toUpperCase())) {
    const result = await cdp.call("Network.getRequestPostData", { requestId: paused.requestId }, sessionId);
    postData = result.postData;
  }
  const body = postData === undefined ? null : Buffer.from(postData, "utf8");
  if (body) headers["Content-Length"] = String(body.length);
  log(`BROWSER_FORWARD ${source.method} ${target.pathname} action=${target.searchParams.get("action") || ""} inline=${inlineLength} body=${body ? body.length : 0}`);
  return new Promise((resolve, reject) => {
    const request = http.request({
      hostname: "127.0.0.1",
      port: directPort,
      path: `${target.pathname}${target.search}`,
      method: source.method,
      headers,
      agent: false,
      timeout: 40000,
    }, (response) => {
      const chunks = [];
      response.on("data", (chunk) => chunks.push(chunk));
      response.on("end", () => {
        const responseHeaders = [];
        for (const [name, value] of Object.entries(response.headers)) {
          if (["connection", "keep-alive", "transfer-encoding", "content-length"].includes(name.toLowerCase())) continue;
          for (const item of Array.isArray(value) ? value : [value]) {
            if (item !== undefined) responseHeaders.push({ name, value: String(item) });
          }
        }
        resolve({
          responseCode: response.statusCode || 500,
          responseHeaders,
          body: Buffer.concat(chunks).toString("base64"),
        });
      });
    });
    request.on("timeout", () => request.destroy(new Error("Relay forwarding timeout")));
    request.on("error", reject);
    if (body) request.write(body);
    request.end();
  });
}

async function main() {
  chrome = spawn(chromePath, [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-first-run",
    "--no-default-browser-check",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "about:blank",
  ], { stdio: ["ignore", "ignore", "pipe"] });
  chrome.stderr.setEncoding("utf8");
  let stderr = "";
  const browserWs = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Chrome startup timeout: ${stderr.slice(-1500)}`)), 25000);
    chrome.stderr.on("data", (chunk) => {
      stderr += chunk;
      const match = stderr.match(/DevTools listening on (ws:\/\/\S+)/);
      if (match) { clearTimeout(timer); resolve(match[1]); }
    });
    chrome.once("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Chrome exited before CDP was ready (${code}): ${stderr.slice(-1500)}`));
    });
  });

  cdp = await Cdp.connect(browserWs);
  const { targetId } = await cdp.call("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await cdp.call("Target.attachToTarget", { targetId, flatten: true });
  await cdp.call("Page.enable", {}, sessionId);
  await cdp.call("Runtime.enable", {}, sessionId);
  await cdp.call("Network.enable", {}, sessionId);
  cdp.on("Runtime.exceptionThrown", (params) => {
    log(`BROWSER_EXCEPTION ${params.exceptionDetails?.text || "unknown"}`);
  });
  cdp.on("Runtime.consoleAPICalled", (params) => {
    if (params.type === "error" || params.type === "warning") {
      const text = (params.args || []).map((arg) => arg.value || arg.description || "").join(" ");
      log(`BROWSER_CONSOLE ${params.type} ${String(text).slice(0, 700)}`);
    }
  });
  cdp.on("Fetch.requestPaused", async (params, eventSessionId) => {
    try {
      const result = await forwardRelay(params, eventSessionId);
      await cdp.call("Fetch.fulfillRequest", { requestId: params.requestId, ...result }, eventSessionId);
    } catch (error) {
      log(`BROWSER_RELAY_ERROR ${error.message}`);
      await cdp.call("Fetch.failRequest", { requestId: params.requestId, errorReason: "Failed" }, eventSessionId);
    }
  });
  await cdp.call("Fetch.enable", { patterns: [{ urlPattern: `${relayOrigin}/*`, requestStage: "Request" }] }, sessionId);
  await cdp.call("Page.navigate", { url: localUrl }, sessionId);

  const deadline = Date.now() + 45000;
  let lastState = "";
  while (Date.now() < deadline) {
    const evaluation = await cdp.call("Runtime.evaluate", {
      expression: `JSON.stringify({label:document.getElementById("status-label")?.textContent||"MISSING",message:document.getElementById("status-message")?.textContent||"",session:document.getElementById("session-id")?.textContent||"",log:document.getElementById("event-log")?.textContent||""})`,
      returnByValue: true,
    }, sessionId);
    const state = JSON.parse(evaluation.result?.value || "{}");
    const summary = `${state.label}: ${state.message}`;
    if (summary !== lastState) { log(`BROWSER_STATE ${summary}`); lastState = summary; }
    if (state.label === "CONNECTED" && state.session && state.session !== "Waiting for Windows") {
      log("BROWSER_CONNECTED");
      break;
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
    if (Date.now() >= deadline) throw new Error(`Browser did not connect: ${summary}; ${String(state.log).slice(-1200)}`);
  }
}

process.on("SIGTERM", () => { void stop(0); });
process.on("SIGINT", () => { void stop(0); });
main().then(() => {
  const watchdog = setTimeout(() => {
    log("BROWSER_WATCHDOG_TIMEOUT");
    void stop(1);
  }, 120000);
  watchdog.unref();
}).catch(async (error) => {
  log(`BROWSER_FATAL ${error.stack || error}`);
  await stop(1);
});
