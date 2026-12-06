# Conduit Velocity 2.0.0

Standalone proxy-side manifest hosting and login discovery. **Conduit is not
required on backend servers.** Velocity resolves the mod list and serves it
directly to Conduit clients before they connect to a backend.

## Install

1. Replace the old companion jar with `conduit-velocity-2.0.0.jar` in Velocity's
   `plugins/` folder. Do not keep two plugin versions installed.
2. Start Velocity once. It creates:
   - `plugins/conduit-velocity/conduit-velocity.properties`
   - `plugins/conduit-velocity/manifest.json`
3. Set `minecraftVersion` to the clients' version and `modLoader` to their
   loader. These cannot be inferred reliably from a proxy or backend.
4. Add mods to `manifest.json`, then restart Velocity. Versions and SHA-512
   hashes are resolved from Modrinth at startup.
5. Make the HTTP port reachable from players, or use an HTTPS reverse proxy
   and set `publicBaseUrl`.

Clients still need Conduit and Fabric API. Hotwire is optional and separately
installed on the client for live loading; otherwise use the restart path.
Clients without Conduit are allowed through by this plugin, although a modded
backend may still require its gameplay mods.

## Proxy configuration

`plugins/conduit-velocity/conduit-velocity.properties`:

```properties
enabled=true
bindAddress=0.0.0.0
httpPort=25566
minecraftVersion=26.3
modLoader=fabric

# Blank uses http://<hostname-the-player-joined>:<httpPort>.
# VELOCITY itself now serves this endpoint.
publicBaseUrl=

# Optional external endpoint override by public join hostname:
# host.play.example.com=https://mods.example.com/conduit
```

External `publicBaseUrl` / `host.*` URLs take precedence over the local
endpoint and must be reachable by players. A reverse proxy with a prefix such
as `/conduit` must route `/conduit/manifest.json` to the plugin's
`/manifest.json`.

**Upgrading from 1.1.0:** clear or update URLs still pointing to the old backend
Conduit HTTP server. Backend Conduit configs and HTTP ports are no longer used.

## Proxy-owned manifest

`plugins/conduit-velocity/manifest.json`:

```json
{
  "schemaVersion": 2,
  "serverName": "My Network",
  "mods": [
    { "slug": "blockus", "required": true }
  ]
}
```

Use a Modrinth slug and boolean `required` flag. An optional `modId` override
can identify the actual Fabric mod ID when it differs from the slug. Schema 1
fully pinned manifests remain accepted for advanced/offline use. The public
wire format stays schema 1 for compatibility with existing clients.

An unresolved required mod, invalid manifest, or occupied HTTP port disables
discovery startup with an error. A failed required pack is never silently
replaced by an empty pack. Fix the error and restart Velocity. There is no
automatic manifest reload command in this version.

## Limits

- Gameplay mods still belong on the backend normally: a Blockus server needs
  Blockus and its dependencies, but **not Conduit**.
- The built-in endpoint supplies one shared proxy/network pack at initial
  login. It does not automatically switch packs between backend servers.
- The proxy never downloads or executes mod jars and does not make arbitrary
  mods safe to live-load.
- Keep normal production proxy/backend forwarding security. Offline mode and
  forwarding disabled were used only for loopback-isolated tests.

## Build and verification

```sh
./gradlew build
```

Requires Java 21+ to build. Output:
`build/libs/conduit-velocity-2.0.0.jar`.

Built against the Velocity 3.5 API and Velocity-provided Gson. Integration
verification is limited to **Minecraft 26.3**, Velocity 4.3.1, Java 25, and a
Fabric backend with Blockus/Fabric API but no Conduit. Evidence is under
`testing/velocity-standalone-results/` at the repository root.
