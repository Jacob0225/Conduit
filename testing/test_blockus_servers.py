"""Exercise each exact Minecraft release with a family jar and required Blockus.

This checks dedicated-server startup, manifest resolution, hashes, and status.
It does not substitute for client download/join or Hotwire tests.
"""
import hashlib
import fcntl
import json
from pathlib import Path
import shutil
import sys
import test_matrix as harness

root = Path(__file__).resolve().parent.parent
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
project = root / 'Conduit Fabric/current'
evidence = root / 'testing/blockus-results'
evidence.mkdir(exist_ok=True)
selected = set(sys.argv[1:])
original_check_http = harness.check_http
def check_blockus_manifest(target):
    original_check_http(target)
    payload = json.loads(harness.request_bytes(f'http://127.0.0.1:{target.conduit_port}/manifest.json'))
    mods = payload.get('mods', [])
    assert len(mods) == 1, f'Expected one resolved Blockus entry, got {mods}'
    assert mods[0].get('required') is True, 'Blockus was not marked required'
    assert 'blockus' in json.dumps(mods[0]).lower(), 'Resolved the wrong mod'
    pinned = next(t for t in matrix['targets'] if t['minecraft'] == target.minecraft)['blockus']
    primary = next((f for f in pinned['files'] if f.get('primary')), pinned['files'][0])
    algorithm = mods[0]['hashAlgorithm'].lower().replace('-', '')
    assert mods[0]['expectedHash'] == primary['hashes'][algorithm], 'Resolved Blockus hash differs from pinned release'
    assert mods[0]['requiredVersion'] == pinned['version_number'], 'Resolved the wrong Blockus version'
harness.check_http = check_blockus_manifest
result_file = evidence / 'server-results.json'
results = json.loads(result_file.read_text()) if result_file.exists() else []
for index, entry in enumerate(matrix['targets']):
    mc = entry['minecraft']
    if selected and mc not in selected:
        continue
    group = next(g for g in matrix['groups'] if g['id'] == entry['group'])
    target = harness.Target('blockus-fabric-' + mc, project, 'fabric', mc,
                            '0.19.5', entry['api'], group['java'], 25,
                            25900 + index, 28900 + index)
    result = {'minecraft': mc, 'family': group['id'], 'test': 'dedicated-server'}
    try:
        jars = list((project / 'build' / group['id'] / 'libs').glob('*.jar'))
        jar = next(p for p in jars if p.name.endswith('-' + matrix['modVersion'] + '.jar'))
        java = harness.java_executable(target)
        harness.provision(target, jar, java)
        mod = next((f for f in entry['blockus']['files'] if f.get('primary')),
                   entry['blockus']['files'][0])
        blockus = harness.download(mod['url'], harness.CACHE_DIR / mod['filename'], mod['hashes']['sha1'])
        shutil.copy2(blockus, target.instance / 'mods' / blockus.name)
        manifest = {'schemaVersion': 2, 'serverName': 'Conduit Test ' + target.id,
                    'mods': [{'slug': 'blockus', 'required': True}]}
        (target.instance / 'config/conduit/manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        harness.smoke(target, 180, java)
        log = harness.LOG_DIR / ('server-' + target.id + '.log')
        shutil.copy2(log, evidence / log.name)
        result.update(passed=True, jar=jar.name,
                      jar_sha256=hashlib.sha256(jar.read_bytes()).hexdigest(),
                      blockus=entry['blockus']['version_number'])
    except Exception as error:
        result.update(passed=False, error=str(error))
    with result_file.with_suffix('.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        results = json.loads(result_file.read_text()) if result_file.exists() else []
        results = [r for r in results if r['minecraft'] != mc] + [result]
        result_file.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(result), flush=True)
raise SystemExit(any(not r['passed'] for r in results))
