"""Real proxy-owned manifest + Hotwire live join, with no backend Conduit.

Uses loopback-only disposable instances, official downloads and an offline test
name, never user credentials or an existing Minecraft instance.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import fabric_client_launcher as launcher
import test_matrix as h
from PIL import Image

root = Path(__file__).resolve().parent.parent
evidence = root / 'testing/velocity-standalone-results'
evidence.mkdir(exist_ok=True)
instance = h.INSTANCE_DIR / 'velocity-standalone-2.0.0-26.3'
proxy_dir = instance / 'proxy'
game = instance / 'client'
target = h.Target('velocity2-backend-26.3', root / 'Conduit Fabric/current', 'fabric', '26.3',
                  '0.19.5', '0.167.0+26.3', 25, 25, 25970, 28970)
proxy_port, http_port = 25971, 28971
processes = []
result = {'minecraft': '26.3', 'velocity': '4.3.1', 'backend_conduit': False, 'passed': False}

def stop(p):
    if p.poll() is None:
        p.terminate()
        try: p.wait(timeout=15)
        except subprocess.TimeoutExpired: p.kill(); p.wait()

def screenshot(name):
    path = evidence / name
    subprocess.run(['import', '-window', 'root', str(path)], check=True)
    return path

def click(x, y):
    subprocess.run(['xdotool', 'mousemove', str(x), str(y), 'click', '1'], check=True)

def matches(path, template):
    def mask(p):
        return {i for i, rgb in enumerate(Image.open(p).convert('RGB').crop((400,531,600,556)).getdata())
                if min(rgb) > 170 and max(rgb)-min(rgb) < 40}
    a,b=mask(path),mask(template)
    return bool(b) and len(a & b)/max(1,len(a|b)) > .94

try:
    for port in (target.minecraft_port, proxy_port, http_port):
        if not h.port_available(port): raise RuntimeError('Test port in use: ' + str(port))
    h.provision(target, None, h.java_executable(target))
    for old in (target.instance / 'mods').glob('conduit-*.jar'): old.unlink()
    shutil.rmtree(target.instance / 'config/conduit', ignore_errors=True)
    versions = json.loads(h.request_bytes('https://api.modrinth.com/v2/project/zFiY2Go0/version?game_versions=%5B%2226.3%22%5D&loaders=%5B%22fabric%22%5D'))
    release = next(v for v in versions if '26.3' in v['game_versions'] and 'fabric' in v['loaders'])
    file = next((f for f in release['files'] if f.get('primary')), release['files'][0])
    blockus = h.download(file['url'], h.CACHE_DIR / file['filename'], file['hashes']['sha1'])
    shutil.copy2(blockus, target.instance / 'mods' / blockus.name)
    props = target.instance / 'server.properties'
    props.write_text(props.read_text()+'\nwhite-list=false\nenforce-secure-profile=false\n')
    result['backend_mod_files'] = sorted(p.name for p in (target.instance/'mods').glob('*.jar'))
    assert not any('conduit' in n.lower() for n in result['backend_mod_files'])
    proxy_dir.mkdir(parents=True, exist_ok=True)
    metadata = json.loads(h.request_bytes('https://fill.papermc.io/v3/projects/velocity/versions/4.3.1/builds/latest'))
    download = metadata['downloads']['server:default']
    proxy_jar = h.download(download['url'], h.CACHE_DIR / download['name'])
    assert hashlib.sha256(proxy_jar.read_bytes()).hexdigest() == download['checksums']['sha256']
    plugin = proxy_dir / 'plugins/conduit-velocity'
    plugin.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root/'Conduit-Velocity/build/libs/conduit-velocity-2.0.0.jar', proxy_dir/'plugins/conduit-velocity-2.0.0.jar')
    (plugin/'conduit-velocity.properties').write_text(f'enabled=true\nbindAddress=127.0.0.1\nhttpPort={http_port}\nminecraftVersion=26.3\nmodLoader=fabric\npublicBaseUrl=\n')
    (plugin/'manifest.json').write_text(json.dumps({'schemaVersion':2,'serverName':'Proxy-only Conduit test','mods':[{'slug':'blockus','required':True}]}))
    (proxy_dir/'velocity.toml').write_text(f'''config-version = "2.7"
bind = "127.0.0.1:{proxy_port}"
motd = "Conduit proxy-only test"
show-max-players = 2
online-mode = false
force-key-authentication = false
player-info-forwarding-mode = "NONE"
forwarding-secret-file = "forwarding.secret"
[servers]
backend = "127.0.0.1:{target.minecraft_port}"
try = ["backend"]
[forced-hosts]
"lobby.example.com" = ["backend"]
"factions.example.com" = ["backend"]
"minigames.example.com" = ["backend"]
[advanced]
connection-timeout = 5000
read-timeout = 30000
''')
    mods = game/'mods'
    mods.mkdir(parents=True,exist_ok=True)
    if list(mods.glob('blockus-*.jar')): raise RuntimeError('Fresh client required; test mods already installed')
    shutil.copy2(root/'build/fabric-compat/conduit-fabric-26.3-2.0.0.jar',mods/'conduit-fabric-26.3-2.0.0.jar')
    shutil.copy2(h.CACHE_DIR/'fabric-api-0.167.0+26.3.jar',mods/'fabric-api-0.167.0+26.3.jar')
    shutil.copy2(h.CACHE_DIR/'hotwire-0.9.6.3-beta+mc26.1-26.3.jar',mods/'hotwire.jar')
    config = game/'config/conduit'; config.mkdir(parents=True,exist_ok=True)
    (config/'client.json').write_text('{"autoStartDownloads":true,"uiSounds":false}')
    (game/'options.txt').write_text('onboardAccessibility:false\nguiScale:2\nrenderDistance:2\nsimulationDistance:5\nmaxFps:30\n')
    client_target = h.Target('proxy-client',target.project,'fabric','26.3','0.19.5',target.fabric_api_version,25,25,proxy_port,http_port)
    command = launcher.command(client_target,game)
    with (evidence/'backend.log').open('w') as bo, (evidence/'proxy.log').open('w') as po, (evidence/'client.log').open('w') as co:
        backend = subprocess.Popen(h.start_command(target,h.java_executable(target)),cwd=target.instance,stdin=subprocess.PIPE,stdout=bo,stderr=subprocess.STDOUT,text=True)
        processes.append(backend); h.wait_until_ready(backend,evidence/'backend.log',180)
        proxy = subprocess.Popen([h.java_executable(target),'-Xms256M','-Xmx768M','-jar',str(proxy_jar)],cwd=proxy_dir,stdin=subprocess.PIPE,stdout=po,stderr=subprocess.STDOUT,text=True)
        processes.append(proxy)
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            if proxy.poll() is not None: raise RuntimeError('Proxy exited: '+h.tail(evidence/'proxy.log'))
            try:
                wire=json.loads(h.request_bytes(f'http://127.0.0.1:{http_port}/manifest.json'))
                assert wire['mods'][0]['expectedHash']==file['hashes']['sha512']
                result['manifest']=wire
                break
            except OSError: time.sleep(1)
        else: raise RuntimeError('Proxy HTTP did not start: '+h.tail(evidence/'proxy.log'))
        client=subprocess.Popen(command,cwd=game,stdout=co,stderr=subprocess.STDOUT,env=dict(os.environ)); processes.append(client)
        result['client_pid']=client.pid
        print('Proxy-only live test running, PID '+str(client.pid),flush=True)
        stage=0; deadline=time.monotonic()+300
        while time.monotonic()<deadline:
            if client.poll() is not None: raise RuntimeError('Client exited: '+h.tail(evidence/'client.log'))
            text=(evidence/'client.log').read_text(errors='replace')
            if stage==0 and 'Installed blockus' in text:
                time.sleep(40); screenshot('hotwire-warning.png'); click(900,486)
                time.sleep(1); click(966,545); time.sleep(1); click(776,510)
                time.sleep(1); subprocess.run(['xdotool','key','Escape']); time.sleep(1); subprocess.run(['xdotool','key','Escape'])
                time.sleep(2); screenshot('before-live.png'); click(500,543); stage=1
            elif stage in (1,2):
                shot=screenshot('current.png')
                template=root/'testing/hotwire-live-results'/('plan-26.3.png' if stage==1 else 'live-26.3.png')
                if matches(shot,template): screenshot('plan.png' if stage==1 else 'live.png'); click(490,543); stage+=1
            if 'ConduitTest joined the game' in (evidence/'backend.log').read_text(errors='replace'):
                backend.stdin.write('give ConduitTest blockus:rainbow_block\n'); backend.stdin.flush()
                time.sleep(8)
                if client.poll() is not None: raise RuntimeError('Client crashed after joining')
                shot=screenshot('joined.png')
                blue=sum(b>150 and r<110 and b>r+40 for r,g,b in Image.open(shot).convert('RGB').crop((770,470,1060,590)).getdata())
                result.update(passed=True,same_client_process=True,blockus_item_rendered=blue>150)
                break
            time.sleep(1)
        else: raise RuntimeError('Client join timed out: '+h.tail(evidence/'client.log'))
except Exception as e:
    result['error']=str(e)
finally:
    for p in reversed(processes): stop(p)
    (evidence/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)
if not result['passed']: raise SystemExit(1)
