# Conduit + Hotwire experiment

Fabric has been promoted out of this experiment into
[`Conduit Fabric`](../../Conduit%20Fabric/README.md), version 2.0.0.
Its current build is in `Conduit Fabric/current`, source templates are in
`Conduit Fabric/sources`, and the previous standalone Fabric projects are in
`Conduit Fabric/old`. Forge and NeoForge experiments remain here unchanged.
Install the official matching Hotwire jar separately; it is not bundled.

The upstream repository was downloaded into `upstream/` at commit
`b65d1527b234dfff1234043692054cc87061cc69` (0.9.5.4-beta).
That checkout is ignored by Git. The integration calls the documented API via
an isolated reflection bridge in `shared/`. No Hotwire implementation is copied.
See upstream `API.md` and `LICENSE.md` for API and distribution terms.

## Flow

Conduit downloads mods through its existing installer. After installation,
choose **Load live**. Accept Hotwire's own opening prompt, then click Load live
again. Conduit submits the downloaded local jars in one tagged change request,
shows every plan line on one scrollable review screen, and offers Apply. Only a DONE
result with no work deferred to next launch enables Join. Futures are never
blocked on the game thread. Refusals, cancellation, exceptions, and missing
Hotwire fall back to an explicit Restart action.

The 26.3 experiment also compares the actual Hotwire runtime inventory before
joining a different server. It plans turning off previous Conduit-managed mods,
turning on matching disabled mods, and adding/updating missing target jars in a
single confirmation. Only after runtime success does it align the on-disk stash.
The 1.21.1 and 26.2 copies still retain their original server-switch restart path.
Hotwire's own blocked mods, dependency rules, and JVM limitations still apply.
There is no promise that every install or server switch can avoid restarting.

1.20.1 is excluded: this Hotwire checkout has no 1.20.1 target. The existing
folder named `Conduit Fabric/26.2` actually configured Minecraft 26.1 when this
experiment was created; the experimental 26.2 copy explicitly targets 26.2.

## Build

From one experimental version directory, run `./gradlew build`. Output is in
that directory's `build/libs`. The shared bridge is compiled into each client
source set. Use a disposable instance for testing. Full in-game integration
testing is required before distributing these experimental jars.

## Loader copies

| Folder | Loader / toolchain | Java | Status |
| --- | --- | --- | --- |
| `../../Conduit Fabric/current` | Fabric Loom | 25 / 21 | promoted, version 2.0.0 |
| `neoforge/26.2`, `neoforge/1.21.1` | ModDevGradle | 25 / 21 | build |
| `forge/1.21.1` | ForgeGradle 7 | 21 | build |
| `forge/26.2` | ForgeGradle 7 (EventBus 7) | 25 | build |

All copies share the same UI: title-screen gear, tabbed settings (slider, theme
picker), sounds and particles. Hotwire only exists on Fabric; on NeoForge and
Forge the reflection bridge reports it missing and the install screen falls back
to Restart. `HotwireServerSwitch` is Fabric-only and excluded from those builds.

Forge 1.21.1 loads mods with Mojang names at runtime (`ModLauncher naming: mcp`),
so its jar needs no remapping.
