"""Real, single-process Hotwire tests. Prompts are accepted through the UI.

Run on a dedicated DISPLAY. No Hotwire implementation is bundled or altered.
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
from PIL import Image
import fabric_client_launcher as launcher
import test_matrix as h

root = Path(__file__).resolve().parent.parent
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
project = root / 'Conduit Fabric/current'
evidence = root / 'testing/hotwire-live-results'
evidence.mkdir(exist_ok=True)
versions = json.loads(h.request_bytes('https://api.modrinth.com/v2/project/6CCeZxnF/version'))
selected = set(sys.argv[1:])
auto_ui = '--auto-ui' in selected
selected.discard('--auto-ui')
retry = '--retry' in selected
selected.discard('--retry')
legacy = '--legacy-hotwire' in selected
selected.discard('--legacy-hotwire')
results_file = evidence / 'results.json'
results = json.loads(results_file.read_text()) if results_file.exists() else []

def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

def click(x, y):
    subprocess.run(['xdotool', 'mousemove', str(x), str(y), 'click', '1'], check=True)

def screenshot(path):
    subprocess.run(['import', '-window', 'root', str(path)], check=True)

def text_matches(current, template, box):
    def mask(path):
        pixels = Image.open(path).convert('RGB').crop(box).getdata()
        return {i for i, rgb in enumerate(pixels) if min(rgb) > 170 and max(rgb) - min(rgb) < 40}
    a, b = mask(current), mask(template)
    return bool(b) and len(a & b) / max(1, len(a | b)) > .94

for index, entry in enumerate(matrix['targets']):
    mc = entry['minecraft']
    if selected and mc not in selected:
        continue
    group = next(g for g in matrix['groups'] if g['id'] == entry['group'])
    result = {'minecraft': mc, 'family': group['id'], 'live_join': False}
    wanted_hotwire = '0.8.0-beta.485' if legacy else '0.9.6.3-beta+'
    release = next((v for v in versions if v['version_number'].startswith(wanted_hotwire)
                    and mc in v['game_versions'] and 'fabric' in v['loaders']), None)
    server = client = None
    try:
        if release is None:
            result['status'] = 'Current Hotwire 0.9.6.3 does not support this exact Minecraft version; older releases not verified'
            continue
        target = h.Target('blockus-fabric-' + mc, project, 'fabric', mc, '0.19.5', entry['api'],
                          group['java'], 25, 25900 + index, 28900 + index)
        jar = next(p for p in (project / 'build' / group['id'] / 'libs').glob('*.jar') if p.name.endswith('-' + matrix['modVersion'] + '.jar'))
        h.install_conduit(target, jar)
        game = h.INSTANCE_DIR / (('hotwire-live-legacy-' if legacy else 'hotwire-live-') + mc)
        mods = game / 'mods'
        mods.mkdir(parents=True, exist_ok=True)
        if retry:
            for old in mods.glob('blockus-*.jar'):
                old.unlink()
            shutil.rmtree(game / 'config/hotwire', ignore_errors=True)
        if list(mods.glob('blockus-*.jar')):
            raise RuntimeError('Use a fresh test directory: Blockus already exists')
        shutil.copy2(jar, mods / jar.name)
        api = h.CACHE_DIR / ('fabric-api-' + entry['api'] + '.jar')
        shutil.copy2(api, mods / api.name)
        file = next((f for f in release['files'] if f.get('primary')), release['files'][0])
        hotwire = h.download(file['url'], h.CACHE_DIR / file['filename'], file['hashes']['sha1'])
        shutil.copy2(hotwire, mods / hotwire.name)
        config = game / 'config/conduit'
        config.mkdir(parents=True, exist_ok=True)
        (config / 'client.json').write_text(json.dumps({'autoStartDownloads': True, 'uiSounds': False}))
        (game / 'options.txt').write_text('onboardAccessibility:false\nrenderDistance:2\nsimulationDistance:5\nguiScale:2\nmaxFps:30\n')
        props = target.instance / 'server.properties'
        props.write_text(props.read_text() + '\nwhite-list=false\nenforce-secure-profile=false\n')
        (target.instance / 'config/conduit/manifest.json').write_text(json.dumps({
            'schemaVersion': 2, 'serverName': 'Conduit Test ' + target.id,
            'mods': [{'slug': 'blockus', 'required': True}]}))
        command = launcher.command(target, game)
        server_log = evidence / ('server-' + mc + '.log')
        client_log = evidence / ('client-' + mc + '.log')
        with server_log.open('w') as so, client_log.open('w') as co:
            server = subprocess.Popen(h.start_command(target, h.java_executable(target)), cwd=target.instance,
                                      stdin=subprocess.PIPE, stdout=so, stderr=subprocess.STDOUT, text=True)
            h.wait_until_ready(server, server_log, 180)
            client = subprocess.Popen(command, cwd=game, env=dict(os.environ), stdout=co, stderr=subprocess.STDOUT)
            result.update(client_pid=client.pid, hotwire=release['version_number'],
                          hotwire_sha1=file['hashes']['sha1'], jar_sha256=hashlib.sha256((mods / jar.name).read_bytes()).hexdigest())
            print(f'[{mc}] live test running; client PID {client.pid}; use UI to Load live, accept prompt and Apply, then Join server', flush=True)
            deadline = time.monotonic() + 480
            ui_stage = 0
            while time.monotonic() < deadline:
                if client.poll() is not None:
                    raise RuntimeError(f'Client exited {client.returncode}; no restart counts as a pass: {h.tail(client_log)}')
                if auto_ui:
                    log_text = client_log.read_text(errors='replace')
                    current = evidence / ('current-' + mc + '.png')
                    if ui_stage == 0 and 'Installed blockus' in log_text:
                        # The real warning remains on screen through its countdown.
                        time.sleep(20)
                        screenshot(evidence / ('warning-' + mc + '.png'))
                        click(885, 486)
                        time.sleep(1)
                        click(966, 545)
                        time.sleep(1)
                        click(776, 510)
                        time.sleep(1)
                        subprocess.run(['xdotool', 'key', 'Escape'], check=True)
                        time.sleep(1)
                        subprocess.run(['xdotool', 'key', 'Escape'], check=True)
                        time.sleep(2)
                        screenshot(current)
                        template = root / 'testing/blockus-results/download-26.3.png'
                        if not text_matches(current, template, (315, 154, 620, 181)):
                            raise RuntimeError('Onboarding did not return to the expected Conduit install screen; no blind Load/Restart click performed')
                        click(500, 543)
                        ui_stage = 1
                    elif ui_stage in (1, 2):
                        screenshot(current)
                        template = evidence / ('plan-26.3.png' if ui_stage == 1 else 'live-26.3.png')
                        if text_matches(current, template, (400, 531, 600, 556)):
                            screenshot(evidence / (('plan-' if ui_stage == 1 else 'live-') + mc + '.png'))
                            click(490, 543)
                            ui_stage += 1
                        elif 'Hotwire live loading failed' in log_text:
                            raise RuntimeError('Conduit reported a live-loading failure; restart fallback was not accepted')
                if 'ConduitTest joined the game' in server_log.read_text(errors='replace'):
                    server.stdin.write('give ConduitTest blockus:rainbow_block\n')
                    server.stdin.flush()
                    time.sleep(8)
                    if client.poll() is not None:
                        raise RuntimeError('Client exited immediately after joining')
                    subprocess.run(['import', '-window', 'root', str(evidence / ('joined-' + mc + '.png'))], check=False)
                    result.update(live_join=True, same_process=True, status='joined with initially absent Blockus, without restarting')
                    break
                time.sleep(1)
            else:
                subprocess.run(['import', '-window', 'root', str(evidence / ('failed-' + mc + '.png'))], check=False)
                raise RuntimeError('Live join timed out; inspect client log and screenshot')
    except Exception as error:
        result['error'] = str(error)
    finally:
        stop(client)
        stop(server)
        with results_file.with_suffix('.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            results = json.loads(results_file.read_text()) if results_file.exists() else []
            results = [r for r in results if r['minecraft'] != mc] + [result]
            results_file.write_text(json.dumps(results, indent=2) + '\n')
        print(json.dumps(result), flush=True)
