# Conduit Fabric 2.0.0

The current Fabric release project has moved out of `experimental`.

- `current/`: active nine-family build project and generated per-version sources.
- `sources/`: maintained Java/resource templates used by the active build.
- `shared/`: Conduit's own shared UI and optional Hotwire API bridge.
- `old/`: previous standalone Fabric projects, preserved with their original versions.

Hotwire remains a separate mod and is not bundled. Only its supported Minecraft
releases are included: 1.21.1, 1.21.4, 1.21.5, 1.21.8, 1.21.10, 1.21.11,
26.1–26.1.2, 26.2, and 26.3.

From the repository root, assemble all release jars without running tests:

```sh
python3 testing/build_fabric_matrix.py --assemble
python3 testing/package_fabric_matrix.py
```

Or build one family from `current/`:

```sh
./gradlew assemble -PcompatGroup=1.21.8
```

Installable jars are collected in `build/fabric-compat/` at the repository root.
The version number is defined once as `modVersion` in
`testing/blockus-matrix.json`. See `current/README.md` for build and test details.
