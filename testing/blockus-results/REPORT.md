# Fabric compatibility results

The active Fabric 2.0.0 build set contains only Hotwire-supported Minecraft releases. The project was promoted to Conduit Fabric/current. Version metadata was updated without rerunning game tests; the jars were checked to contain exactly the previously live-tested files apart from fabric.mod.json.

This is the restart-only baseline. For actual same-process Hotwire tests and current live-loading restrictions, see `LIVE-LOADING-RESULTS.md` in the jar folder or `testing/hotwire-live-results/REPORT.md` in the repository. The final jars include corrections found during live testing; baseline hashes identify the earlier tested revision, while live-test hashes identify the corrected jars.

These are experimental Fabric builds. Hotwire is optional, separate, and was not installed for this matrix.

| Minecraft | Shared jar family | Blockus download | Normal join after restart |
|---|---|---|---|
| 1.21.1 | 1.21.1 | PASS | PASS |
| 1.21.4 | 1.21.4 | PASS | PASS |
| 1.21.5 | 1.21.5 | PASS | PASS |
| 1.21.8 | 1.21.8 | PASS | PASS |
| 1.21.10 | 1.21.10 | PASS | PASS |
| 1.21.11 | 1.21.11 | PASS | PASS |
| 26.1 | 26.1.x | PASS | PASS |
| 26.1.1 | 26.1.x | PASS | PASS |
| 26.1.2 | 26.1.x | PASS | PASS |
| 26.2 | 26.2 | PASS | PASS |
| 26.3 | 26.3 | PASS | PASS |

## Test scope

- Real dedicated servers and graphical clients, isolated loopback-only test instances.
- Required Blockus slug manifest resolved at server startup; downloaded jar SHA-1 checked against pinned official release metadata.
- The game was stopped and relaunched by the test harness between download and join. The on-screen restart button itself is not an end-to-end assertion of this matrix.
- No Hotwire live loading, live removal, cross-server switching, or NeoForge claims are made here.
- Optional Mod Menu integration and every settings control were not exhaustively exercised by the automated join matrix.
- No forward-compatibility claim beyond the exact listed Minecraft versions.

- All 17 existing restart unit tests passed in the 26.3 compatibility build.
- Manual 26.3 UI check: no Conduit gear on the main menu; top-left gear on Multiplayer opens the rendered Conduit settings screen. Screenshots are saved alongside this report.

## Issues found

- Fixed Minecraft rendering, widget, screen-event, identifier, and matrix-stack API differences with generated per-family adaptations.
- Fixed Java 25 mixin configuration leaking into Java 21 version families.
- Fixed normal reconnect calls constructing an empty transfer state; normal joins now pass null.
- Fixed 26.2 patched FreeType resolution through the official Mojang library repository.
- Fixed the server-list badge injection name on 1.21.9–1.21.11.
- Moved the settings gear to the multiplayer menu, top-left, in all generated families.
- External Blockus issue: both releases tagged for 1.21.2 on Modrinth embed a Minecraft >=1.21.3 requirement. Restrictions were not overridden; Conduit alone was tested on 1.21.2.
- Offline test-name authentication warnings and software-renderer warnings are test-environment limitations, not account or live-service verification.

- Early test launches used simulation distance 2, which vanilla rejects and resets; the harness now uses 5. This did not prevent the recorded joins.

## Artifacts

Installable jars and SHA-256 hashes are in `build/fabric-compat/`. Do not install source jars or multiple Conduit families together.

Raw evidence: `testing/blockus-results/`; reproducible inputs: `testing/blockus-matrix.json`.
