"""Collect only current Fabric family jars, with hashes and honest test status."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

root = Path(__file__).resolve().parent.parent
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
project = root / 'Conduit Fabric/current'
destination = root / 'build/fabric-compat'
destination.mkdir(parents=True, exist_ok=True)
clients = {r['minecraft']: r for r in json.loads((root / 'testing/blockus-results/client-results.json').read_text())}
live_file = root / 'testing/hotwire-live-results/results.json'
live = json.loads(live_file.read_text()) if live_file.exists() else []
live_hashes = {r.get('jar_sha256') for r in live if r.get('live_join')}
artifacts = []
previous_artifacts = json.loads((destination / 'artifacts.json').read_text()) if (destination / 'artifacts.json').exists() else []
for group in matrix['groups']:
    jar = next(p for p in (project / 'build' / group['id'] / 'libs').glob('*.jar') if p.name.endswith('-' + matrix['modVersion'] + '.jar'))
    shutil.copy2(jar, destination / jar.name)
    digest = hashlib.sha256(jar.read_bytes()).hexdigest()
    metadata_only = False
    tested_group = group.get('testedGroup', group['id'])
    if digest not in live_hashes:
        previous = next((p for p in (project / 'build' / tested_group / 'libs').glob('*.jar')
                         if not p.name.endswith('-sources.jar') and hashlib.sha256(p.read_bytes()).hexdigest() in live_hashes), None)
        if previous is None:
            raise RuntimeError('Original artifact has no successful live-test hash: ' + tested_group)
        with zipfile.ZipFile(previous) as before, zipfile.ZipFile(jar) as after:
            names = set(before.namelist()) - {'fabric.mod.json'}
            metadata_only = names == set(after.namelist()) - {'fabric.mod.json'} and all(before.read(n) == after.read(n) for n in names)
        if not metadata_only:
            raise RuntimeError('Repackaged jar changed more than version metadata: ' + group['id'])
    for mc in group['versions']:
        result = clients.get(mc, {})
        if result.get('join') and result.get('jar_sha256') != digest and digest not in live_hashes and not metadata_only:
            raise RuntimeError('Tested jar changed since client verification: ' + mc)
    artifacts.append({'file': jar.name, 'minecraft': group['versions'], 'sha256': digest,
                      'metadataOnlyTransformOfTestedGroup': tested_group if metadata_only else None})
current_names = {a['file'] for a in artifacts}
for previous in previous_artifacts:
    if previous['file'] not in current_names:
        (destination / Path(previous['file']).name).unlink(missing_ok=True)
(destination / 'artifacts.json').write_text(json.dumps(artifacts, indent=2) + '\n')
lines = ['# Fabric compatibility results', '',
         'The active Fabric 2.0.0 build set contains only Hotwire-supported Minecraft releases. The project was promoted to Conduit Fabric/current. Version metadata was updated without rerunning game tests; the jars were checked to contain exactly the previously live-tested files apart from fabric.mod.json.', '',
         'This is the restart-only baseline. For actual same-process Hotwire tests and current live-loading restrictions, see `LIVE-LOADING-RESULTS.md` in the jar folder or `testing/hotwire-live-results/REPORT.md` in the repository. The final jars include corrections found during live testing; baseline hashes identify the earlier tested revision, while live-test hashes identify the corrected jars.', '',
         'These are experimental Fabric builds. Hotwire is optional, separate, and was not installed for this matrix.', '',
         '| Minecraft | Shared jar family | Blockus download | Normal join after restart |',
         '|---|---|---|---|']
for target in matrix['targets']:
    result = clients.get(target['minecraft'], {})
    download = 'PASS' if result.get('download') else ('BLOCKED: Blockus metadata' if target['minecraft'] == '1.21.2' else 'NOT PASSED')
    join = 'PASS (Conduit only)' if result.get('scope') and result.get('join') else ('PASS' if result.get('join') else 'NOT PASSED')
    lines.append(f"| {target['minecraft']} | {target['group']} | {download} | {join} |")
lines += ['', '## Test scope', '',
          '- Real dedicated servers and graphical clients, isolated loopback-only test instances.',
          '- Required Blockus slug manifest resolved at server startup; downloaded jar SHA-1 checked against pinned official release metadata.',
          '- The game was stopped and relaunched by the test harness between download and join. The on-screen restart button itself is not an end-to-end assertion of this matrix.',
          '- No Hotwire live loading, live removal, cross-server switching, or NeoForge claims are made here.',
          '- Optional Mod Menu integration and every settings control were not exhaustively exercised by the automated join matrix.',
          '- No forward-compatibility claim beyond the exact listed Minecraft versions.', '',
          '- All 17 existing restart unit tests passed in the 26.3 compatibility build.',
          '- Manual 26.3 UI check: no Conduit gear on the main menu; top-left gear on Multiplayer opens the rendered Conduit settings screen. Screenshots are saved alongside this report.', '',
          '## Issues found', '',
          '- Fixed Minecraft rendering, widget, screen-event, identifier, and matrix-stack API differences with generated per-family adaptations.',
          '- Fixed Java 25 mixin configuration leaking into Java 21 version families.',
          '- Fixed normal reconnect calls constructing an empty transfer state; normal joins now pass null.',
          '- Fixed 26.2 patched FreeType resolution through the official Mojang library repository.',
          '- Fixed the server-list badge injection name on 1.21.9–1.21.11.',
          '- Moved the settings gear to the multiplayer menu, top-left, in all generated families.',
          '- External Blockus issue: both releases tagged for 1.21.2 on Modrinth embed a Minecraft >=1.21.3 requirement. Restrictions were not overridden; Conduit alone was tested on 1.21.2.',
          '- Offline test-name authentication warnings and software-renderer warnings are test-environment limitations, not account or live-service verification.', '',
          '- Early test launches used simulation distance 2, which vanilla rejects and resets; the harness now uses 5. This did not prevent the recorded joins.', '',
          '## Artifacts', '',
          'Installable jars and SHA-256 hashes are in `build/fabric-compat/`. Do not install source jars or multiple Conduit families together.', '',
          'Raw evidence: `testing/blockus-results/`; reproducible inputs: `testing/blockus-matrix.json`.', '']
(root / 'testing/blockus-results/REPORT.md').write_text('\n'.join(lines))
(destination / 'TEST-RESULTS.md').write_text('\n'.join(lines))
print(destination)
