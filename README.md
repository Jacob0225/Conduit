# Conduit for Server Owners

Conduit lets players join your modded server without hunting down mods first.
You list your mods once on the server. When a player with Conduit joins, it
shows them what's missing, downloads the exact versions from Modrinth, checks
each file's SHA-512 hash, and restarts their game ready to play.

Players without Conduit can still join the normal way. Conduit is optional on
the client side.

---

## 1. What you need

| | |
|---|---|
| **Server** | A Fabric or NeoForge server running a supported Minecraft version |
| **Conduit jar** | The jar that matches your loader *and* Minecraft version (for example `conduit-neoforge-1.1.0.jar` for NeoForge 1.21.1) |
| **A free TCP port** | Conduit runs a small web endpoint, **25566** by default, alongside the normal Minecraft port |
| **Internet access** | The server looks up each mod on Modrinth (`api.modrinth.com`) when it starts |
| **Velocity** *(optional)* | Only if your network runs behind a Velocity proxy. See [section 7](#7-running-behind-velocity) |

> The loader matters. A NeoForge server's manifest resolves NeoForge builds
> of each mod, and a Fabric server's resolves Fabric builds. Use the Conduit
> jar for the loader your server actually runs.

---

## 2. Install Conduit on the server

1. Stop the server.
2. Copy the Conduit jar into the server's `mods/` folder.
3. Start the server once, then stop it.

That first start creates the config folder:

```
config/conduit/
  conduit-server.properties   ← network settings
  manifest.json               ← your mod list
```

---

## 3. Create your mod list (`manifest.json`)

### Using the Manifest Builder (recommended)

The [Conduit Manifest Builder](https://jacob0225.github.io/Conduit/manifest-builder.html)
provides an easy way to create your server's mod list without manually editing JSON.

Once you've created your manifest, save it as `manifest.json` in your
server's `config/conduit/` folder.

### Manual configuration

If you prefer to configure your mod list manually, open
`config/conduit/manifest.json`. Each mod needs its **Modrinth slug**
and whether it's **required**:

```json
{
  "schemaVersion": 2,
  "serverName": "My Conduit Server",
  "mods": [
    { "slug": "create","required": true  },
    { "slug": "jei","required": true  },
    { "slug": "jade","required": false }
  ]
}
```

**Finding a slug:** it's the last part of the mod's Modrinth URL.
`https://modrinth.com/mod/create` has the slug `create`. The 8-character
project ID (for example `AANobbMI`) works too.

**Fields:**

| Field | Meaning |
|---|---|
| `schemaVersion` | Keep this at `2` |
| `serverName` | The name players see in the download screen |
| `slug` | The mod's Modrinth slug or project ID |
| `required` | `true`: players must install it to play. `false`: it's offered as optional, and players can skip it |
| `modId` *(optional)* | Only needed when the mod's internal ID differs from its Modrinth slug |

When the server starts, Conduit asks Modrinth for the newest build of each mod
that matches your loader and Minecraft version, and records its version and
hash. You don't type versions or hashes yourself.

**Tips:**

- List **every** client-side mod players need, including libraries such as
  Architectury or Cloth Config if they're required. Conduit only installs what
  the manifest lists.
- Leave server-only mods out, such as performance or admin tools that clients
  don't need.
- Keep the jar versions in your server's `mods/` folder in step with what
  Modrinth serves. If a mod updates on Modrinth and your server jar doesn't, the
  versions can drift apart. Restarting the server re-resolves the list.

Save the file and start the server. The log should show a line like:

```
Conduit manifest loaded (schema 2): 3 mod(s) from 'My Conduit Server'
```

If a slug can't be found, you'll see `Could not resolve Modrinth slug '...'`.
Conduit skips that mod, so check the spelling and that the mod has a build for
your loader and Minecraft version.

---

## 4. Open the port (`conduit-server.properties`)

Players download the mod list from a small HTTP endpoint on your server, so
they need to be able to reach it.

```properties
enabled=true
bindAddress=0.0.0.0
httpPort=25566
publicBaseUrl=
workerThreads=4
logRequests=false
diagnosticsEnabled=true
```

| Setting | What it does |
|---|---|
| `enabled` | `false` turns the endpoint off |
| `bindAddress` | Keep `0.0.0.0` for normal hosting. Use `127.0.0.1` only if a reverse proxy on the same machine forwards to Conduit |
| `httpPort` | Any free TCP port (1–65535). **Forward this port** in your router or firewall, in addition to your Minecraft port |
| `publicBaseUrl` | Leave blank in most cases. Conduit then uses whatever address the player typed to join, plus `httpPort`. Set it to a full URL such as `https://mods.example.com/conduit` if the endpoint is reached through a proxy, a domain or a different address |
| `workerThreads` | Threads serving requests (1–16). The default of 4 is plenty for most servers |
| `logRequests` | `true` logs every manifest request, which helps with troubleshooting |
| `diagnosticsEnabled` | Serves a small status response at `/` so you can check the endpoint is up |

Players never configure the port. The server tells their client which port
to use while they're logging in.

### Hosting panels (Pterodactyl, Apex, BisectHosting and others)

Most hosts only give you one port. In that case:

1. Ask your host for, or allocate in your panel, a **second port**.
2. Set `httpPort` to that port number.
3. Restart.

If your host can't give you a second port, put the manifest behind a website
or reverse proxy and set `publicBaseUrl` to its address.

### Check it works

From any computer outside your network, open:

```
http://your-server-address:25566/
http://your-server-address:25566/manifest.json
```

The first shows a small status response. The second shows your resolved mod
list. If neither loads, the port isn't forwarded or a firewall is blocking it.

---

## 5. What players do

Tell your players this:

1. Install **Conduit** (the same loader and Minecraft version as the server)
   into their own `mods/` folder.
2. Add your server in the multiplayer menu. Conduit-enabled servers show a
   small Conduit badge in the server list.
3. Join. If mods are missing, a **Conduit – Mod Sync** screen lists them, and
   the player can:
   - **Download** to fetch and verify everything,
   - **Skip** to join without downloading (joining without required mods
     will usually fail at the normal mod check),
   - **Cancel** to go back.
4. After downloading, press **Restart**. When the game reopens, they join
   again and they're in.

**Switching servers:** Conduit remembers which mods it installed for each
server. When a player moves to a different Conduit server, mods the new server
doesn't list are moved into a per-server stash, and that server's mods are
restored. Mods a player installed by hand are never touched.

**Client settings:** the **CONDUIT** gear button on the title screen (or
`config/conduit/client.json`) changes the theme, makes the download screen more
compact, or starts downloads automatically.

---

## 6. Updating your mod list

1. Stop the server.
2. Edit `config/conduit/manifest.json` by adding, removing or changing entries.
3. Update the matching jars in the server's `mods/` folder.
4. Start the server and check the log for the mod count.
5. Players reconnect. Anyone who needs changes is shown the download screen
   again, and everyone else joins as normal.

---

## 7. Running behind Velocity

If players connect through a Velocity proxy:

1. Keep Conduit installed on each **backend** server, set up as above.
2. Put `conduit-velocity-1.1.0.jar` in Velocity's `plugins/` folder and restart
   Velocity.
3. Edit `plugins/conduit-velocity/conduit-velocity.properties`:

   ```properties
   enabled=true
   httpPort=25566

   # The URL players' computers can reach. Not a private backend address.
   # Conduit adds /manifest.json to it.
   publicBaseUrl=https://mods.example.com/conduit

   # Optional: a different manifest per hostname players join with
   host.modpack.example.com=https://cdn.example.com/modpack
   ```

4. Make sure the backend's Conduit endpoint is reachable from the internet at
   that URL.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Players join and never see a download screen | They don't have Conduit installed, or the endpoint is unreachable. Check `http://your-server:25566/` from outside your network. The server log shows `Client could not reach the optional Conduit endpoint` when this happens |
| `Could not resolve Modrinth slug` in the log | The slug is misspelled, or Modrinth has no build for your loader and Minecraft version |
| Log says the manifest has `0 mod(s)` | The JSON is invalid (check commas and quotes in a JSON validator) or every slug failed to resolve |
| Players get "Conduit is preparing the required mods. Reconnect after setup finishes." | Normal. Their client is installing mods. They should finish the download, restart and join again |
| Players crash after downloading | A mod they need isn't in the manifest (often a library), or the server's jar version differs from what Modrinth served. Add the missing mod, or align the versions |
| Port is in use on startup | Change `httpPort` to another free port and forward that one instead |
| Behind a proxy or custom domain, downloads fail | Set `publicBaseUrl` to the address players can actually reach |

Still stuck? Set `logRequests=true`, restart, have a player try to join, and
check the server log for the request.
