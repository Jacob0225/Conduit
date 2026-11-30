"""Summarize live-loading evidence separately from restart-based verification."""
import json
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
folder = root / 'testing/hotwire-live-results'
results = {r['minecraft']: r for r in json.loads((folder / 'results.json').read_text())}
lines = ['# Hotwire live-loading results', '',
         'This report supersedes any implication that restart-based joining proves live loading.', '',
         'Only Hotwire-supported releases are in the active Fabric 2.0.0 build matrix at Conduit Fabric/current. Unsupported historical attempts remain in the raw evidence. Version-only metadata changes and the folder move do not change the tested code; no game tests were rerun for this cleanup.', '',
         'Official Hotwire project: https://modrinth.com/mod/irenehotwire', '',
         '| Minecraft | Conduit jar family | Live loading + normal join | Blockus item rendering |', '|---|---|---|---|']
for target in matrix['targets']:
    r = results.get(target['minecraft'], {})
    status = 'PASS, same client process' if r.get('live_join') else r.get('error', r.get('status', 'NOT YET VERIFIED'))
    log = folder / ('client-' + target['minecraft'] + '.log')
    if not r.get('live_join') and log.exists() and 'Hotwire has no slice for Minecraft' in log.read_text(errors='replace'):
        status = 'BLOCKED: no Hotwire game slice; older 0.8 fallback also checked'
    shot = folder / ('joined-' + target['minecraft'] + '.png')
    rendered = 'not verified'
    if r.get('live_join') and shot.exists():
        pixels = Image.open(shot).convert('RGB').crop((770, 470, 1060, 590)).getdata()
        blue = sum(b > 150 and red < 110 and b > red + 40 for red, g, b in pixels)
        rendered = 'PASS (rainbow block)' if blue > 150 else 'NOT PASSED / inspect screenshot'
    lines.append(f"| {target['minecraft']} | {target['group']} | {status.replace('|', '/').replace(chr(10), ' ')} | {rendered} |")
lines += ['', '## What a pass means', '',
          '- A fresh isolated Fabric client started with Conduit, Fabric API, and the official separate Hotwire jar. Blockus was absent at launch.',
          '- A real local dedicated server required Blockus through the schema-2 slug manifest.',
          '- Conduit downloaded Blockus, Hotwire warning/onboarding was acknowledged through its UI, and Conduit displayed its live-change plan.',
          '- The plan was applied through the UI, followed by Conduit\'s normal Join server action. The original client process stayed alive throughout.',
          '- The server recorded world entry; the client remained alive for at least eight more seconds. Screenshots and full client/server logs are in this directory.',
          '- Tests used official Hotwire 0.9.6.3-beta. Neither its jar nor its implementation was modified or bundled with Conduit.', '',
          '## Limits', '',
          '- The older official Hotwire jar explicitly lists only 1.21.1, 1.21.4, 1.21.5, 1.21.8, 1.21.10, and 1.21.11 in fabric.mod.json. Its ranges were not overridden.',
          '- Thus 1.21.2/3, 1.21.6/7, and 1.21.9 are blocked with current Hotwire even where Conduit itself passed restart-based joining. An older official 0.8.0 build was also attempted on 1.21.3; it explicitly logged that no game slice exists for this version, despite its broader metadata.',
          '- Blockus also has its own incompatible 1.21.2 package metadata, documented in the baseline report.',
          '- This does not establish arbitrary-mod compatibility, long-term stability, live unloading, mod updates, or cross-server swapping.',
          '- Offline-name authentication/Realms warnings are expected in these credential-free loopback tests.', '',
          '- Blockus 1.21.11 emits missing-texture-reference warnings for several potted plants in both the ordinary-startup baseline and live loading. The rainbow-block check does not certify every Blockus model.', '',
          '## Corrections found by this test', '',
          '- Restored Conduit\'s completed live-install screen after Hotwire returned to a parent screen during resource reload.',
          '- On 1.21.1, register model locations for newly added items (the older item renderer builds this lookup at startup), then await a fresh resource reload before returning to Join.', '',
          'The earlier restart-only evidence is in `testing/blockus-results/REPORT.md`.', '']
(folder / 'REPORT.md').write_text('\n'.join(lines))
destination = root / 'build/fabric-compat'
destination.mkdir(parents=True, exist_ok=True)
(destination / 'LIVE-LOADING-RESULTS.md').write_text('\n'.join(lines))
print(folder / 'REPORT.md')
