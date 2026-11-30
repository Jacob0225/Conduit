"""Run real clients against isolated servers: download, restart, normal join.

Hotwire is deliberately not installed. No account credentials or user instance
are used. Set DISPLAY to a dedicated Xvfb display before running.
"""
import hashlib
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import fabric_client_launcher as launcher
import test_matrix as h


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


root = Path(__file__).resolve().parent.parent
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
evidence = root / 'testing/blockus-results'
project = root / 'Conduit Fabric/current'
result_file = evidence / 'client-results.json'
results = json.loads(result_file.read_text()) if result_file.exists() else []
selected = set(sys.argv[1:])
conduit_only = '--conduit-only' in selected
selected.discard('--conduit-only')
for index, entry in enumerate(matrix['targets']):
    mc = entry['minecraft']
    if selected and mc not in selected:
        continue
    group = next(g for g in matrix['groups'] if g['id'] == entry['group'])
    target = h.Target('blockus-fabric-' + mc, project, 'fabric', mc, '0.19.5',
                      entry['api'], group['java'], 25, 25900 + index, 28900 + index)
    result = {'minecraft': mc, 'family': group['id'], 'download': False, 'join': False}
    if conduit_only:
        result['scope'] = 'Conduit only; Blockus metadata incompatible'
    server = None
    try:
        jar = next(p for p in (project / 'build' / group['id'] / 'libs').glob('*.jar')
                   if p.name.endswith('-' + matrix['modVersion'] + '.jar'))
        # The server must have been provisioned by test_blockus_servers.py.
        h.install_conduit(target, jar)
        if conduit_only:
            for old in (target.instance / 'mods').glob('blockus-*.jar'):
                old.unlink()
        game = h.INSTANCE_DIR / ('blockus-client-' + mc)
        mods = game / 'mods'
        mods.mkdir(parents=True, exist_ok=True)
        # Remove only this harness's old test copies, never user mods.
        for old in mods.glob('*.jar'):
            old.unlink()
        shutil.copy2(jar, mods / jar.name)
        api = h.CACHE_DIR / ('fabric-api-' + entry['api'] + '.jar')
        shutil.copy2(api, mods / api.name)
        config = game / 'config/conduit'
        config.mkdir(parents=True, exist_ok=True)
        (config / 'client.json').write_text(json.dumps({'autoStartDownloads': True, 'uiSounds': False}))
        (game / 'options.txt').write_text('onboardAccessibility:false\nrenderDistance:2\nsimulationDistance:5\nguiScale:2\nmaxFps:30\n')
        props = target.instance / 'server.properties'
        props.write_text(props.read_text() + '\nwhite-list=false\nenforce-secure-profile=false\n')
        manifest = {'schemaVersion': 2, 'serverName': 'Conduit Test ' + target.id,
                    'mods': [] if conduit_only else [{'slug': 'blockus', 'required': True}]}
        (target.instance / 'config/conduit/manifest.json').write_text(json.dumps(manifest))
        command = launcher.command(target, game)
        server_log = evidence / ('client-server-' + mc + '.log')
        with server_log.open('w') as out:
            server = subprocess.Popen(h.start_command(target, h.java_executable(target)),
                                      cwd=target.instance, stdin=subprocess.PIPE, stdout=out,
                                      stderr=subprocess.STDOUT, text=True)
            h.wait_until_ready(server, server_log, 180)
            for stage in (('join',) if conduit_only else ('download', 'join')):
                log = evidence / (stage + '-client-' + mc + '.log')
                print(f'[{mc}] {stage} client', flush=True)
                with log.open('w') as client_log:
                    client = subprocess.Popen(command, cwd=game, env=dict(os.environ),
                                              stdout=client_log, stderr=subprocess.STDOUT)
                    try:
                        deadline = time.monotonic() + 150
                        while time.monotonic() < deadline:
                            if client.poll() is not None:
                                raise RuntimeError(f'{stage} client exited {client.returncode}: {h.tail(log)}')
                            if stage == 'download':
                                found = list(mods.glob('blockus-*.jar'))
                                if found:
                                    expected = next((f for f in entry['blockus']['files'] if f.get('primary')), entry['blockus']['files'][0])
                                    actual = hashlib.sha1(found[0].read_bytes()).hexdigest()
                                    if actual == expected['hashes']['sha1']:
                                        result['download'] = True
                                        # Leave time for the completion screen to render.
                                        time.sleep(3)
                                        subprocess.run(['import', '-window', 'root', str(evidence / ('download-' + mc + '.png'))], check=False)
                                        break
                            elif 'ConduitTest joined the game' in server_log.read_text(errors='replace'):
                                result['join'] = True
                                time.sleep(4)
                                if client.poll() is not None:
                                    result['join'] = False
                                    raise RuntimeError('Client exited immediately after joining: ' + h.tail(log))
                                subprocess.run(['import', '-window', 'root', str(evidence / ('joined-' + mc + '.png'))], check=False)
                                break
                            time.sleep(1)
                        else:
                            raise RuntimeError(f'{stage} timed out: {h.tail(log)}')
                    finally:
                        stop(client)
                if stage == 'download':
                    time.sleep(2)
        result['jar_sha256'] = hashlib.sha256(jar.read_bytes()).hexdigest()
    except Exception as error:
        result['error'] = str(error)
    finally:
        if server is not None:
            stop(server)
    with result_file.with_suffix('.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        results = json.loads(result_file.read_text()) if result_file.exists() else []
        results = [r for r in results if r['minecraft'] != mc] + [result]
        result_file.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(result), flush=True)
raise SystemExit(any(not r['join'] for r in results))
