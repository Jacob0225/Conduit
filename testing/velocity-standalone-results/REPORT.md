# Conduit Velocity 2.0.0 standalone verification

Minecraft integration testing: **26.3 only**. Velocity 4.3.1, Java 25,
Fabric Loader 0.19.5, Fabric API 0.167.0+26.3, and Blockus 2.18.4+26.3.

## Verified

- The proxy loaded Conduit Velocity 2.0.0 and served its own HTTP manifest.
- The proxy's schema-2 manifest resolved the Blockus slug to the correct version
  and SHA-512 hash. The client read the compatible schema-1 wire response.
- Backend mod jars were only Blockus and Fabric API. No Conduit jar, backend
  Conduit configuration, or backend Conduit HTTP service was present.
- A fresh client started with Conduit and separately installed official Hotwire,
  with Blockus absent. It discovered the proxy endpoint during proxy login.
- Velocity ended the first login cleanly for setup. The client downloaded Blockus,
  accepted the actual Hotwire warning/onboarding, applied the live-change plan,
  and used Conduit's normal Join action through Velocity.
- The same client process entered the backend world without restarting. A
  server-issued Blockus rainbow block rendered correctly in the player's hand.
- The final built plugin also passed a standalone proxy HTTP smoke check with
  **no backend process running at all**; its exact jar SHA-256 is recorded in
  `final-proxy-smoke.json`.
- All 21 unit checks passed for manifest parsing, validation, resolution failures,
  Modrinth file selection, config loading, HTTP routes, and client wire encoding.

## Evidence and limits

`result.json`, `client.log`, `proxy.log`, `backend.log`, `joined.png`, and the
live-plan screenshots record the full 26.3 integration run. Final validation
hardening was covered by unit checks and the final-jar proxy HTTP smoke check.
The Hotwire onboarding step required manual UI completion during this run; the
reusable harness now allows a longer countdown before clicking.

No other Minecraft version completed an integration run. An initial disposable
older-version setup stopped at proxy configuration validation before any client
joined; it was abandoned when the user restricted testing to 26.3.

These are isolated loopback/offline-name tests without user account credentials.
Offline-mode/forwarding-disabled warnings are intentional test setup, not a
production recommendation. The plugin provides one shared initial-login pack;
automatic per-backend switching and arbitrary-mod compatibility are not claimed.
All owned test clients, proxies, servers, and displays were stopped afterward.
