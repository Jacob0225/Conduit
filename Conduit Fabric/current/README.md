# Conduit Fabric 2.0.0

This project generates narrowly scoped Minecraft API adaptations from the
source templates in `../sources/`, with shared code in `../shared/`.
The previous standalone projects are archived in `../old/`.
It does not bundle Hotwire. Hotwire remains an optional, separately installed
mod; the ordinary restart path must work without it.

Version families, exact Minecraft releases, Fabric API versions, and pinned
Blockus test downloads are recorded in `testing/blockus-matrix.json` at the
repository root. A family is a compatibility candidate, not automatically a
promise that every client path has passed. The active published targets are
1.21.1, 1.21.4, 1.21.5, 1.21.8, 1.21.10, 1.21.11, 26.1–26.1.2, 26.2,
and 26.3, matching Hotwire's support. Internal compilation baselines stay
unchanged to preserve the already-tested bytecode.

From this directory, with Java 25 installed:

```sh
./gradlew build -PcompatGroup=1.21.8
```

The ordinary installable jar (not the sources jar) is under
`build/<family>/libs/`. Java 21 is required to run the 1.21.x builds; Java 25 is
required for 26.x. Minecraft version metadata lists only each family's exact
releases, not future versions.

From the repository root:

```sh
python3 testing/build_fabric_matrix.py
python3 testing/test_blockus_servers.py
DISPLAY=:97 python3 testing/test_blockus_clients.py 1.21.1
```

The client harness needs an isolated X display and provisioned test servers.
It uses offline test names against loopback-only servers, downloads missing
Blockus through Conduit's automatic-download setting, checks the downloaded jar
hash, restarts the game, and verifies a normal server join. It never opens a
user's Minecraft instance or uses account credentials. Results and logs are in
`testing/blockus-results/`.

Known external limitation: Blockus versions 2.10.0 and 2.10.1 are tagged for
1.21.2 on Modrinth, but their embedded Fabric metadata requires Minecraft
1.21.3–1.21.4. Do not override that restriction or call 1.21.2+Blockus tested.

## Live-loading tests

The restart baseline is not evidence of live loading. Actual single-process
tests and screenshots are in `testing/hotwire-live-results/`, with a separate
`REPORT.md`. The test installs the official Hotwire jar separately, starts
without Blockus, accepts the upstream warning through the UI, applies the
Conduit live-change plan, and joins normally without replacing the process.

```sh
DISPLAY=:97 python3 testing/test_hotwire_live.py 26.3 --auto-ui
python3 testing/report_hotwire_live.py
```

The UI harness requires Pillow, ImageMagick, xdotool, and a dedicated 1280x720
display. `--retry` resets only this harness's isolated test state. Current
Hotwire 0.9.6.3 explicitly excludes 1.21.2/3, 1.21.6/7, and 1.21.9; do not
those patches are also excluded from the active Conduit build matrix.
