"use strict";

// Public-preview defaults. The v4 Windows launcher serves this same route with
// its actual relay and loopback origins when the page is opened locally.
window.ARENA_DIRECT_CONFIG = {
  relayOrigin: window.location.origin,
  localOrigin: "http://127.0.0.1:8766",
  transportVersion: "4.0.0",
};
