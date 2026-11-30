"""Isolated offline-name Fabric client launcher, using official pinned downloads."""
import json
import concurrent.futures
import hashlib
import fcntl
import os
from pathlib import Path
import platform
import urllib.parse
import zipfile
import test_matrix as h


def allowed(library):
    result = not library.get('rules')
    for rule in library.get('rules', []):
        system = rule.get('os', {})
        if system.get('name', 'linux') != 'linux':
            continue
        if system.get('arch') and system['arch'] not in ('x86_64', 'amd64', 'x86'):
            continue
        if rule.get('features'):
            continue
        result = rule['action'] == 'allow'
    return result


def coordinate(name):
    parts = name.split(':')
    group, artifact, version = parts[:3]
    suffix = '-' + parts[3] if len(parts) > 3 else ''
    return f"{group.replace('.', '/')}/{artifact}/{version}/{artifact}-{version}{suffix}.jar"


def command(target, game_dir):
    lock = h.CACHE_DIR / 'client-download.lock'
    with lock.open('w') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        return _command(target, game_dir)


def _command(target, game_dir):
    # Metadata is supplied by Mojang and Fabric, not a third-party launcher.
    manifest = json.loads(h.request_bytes('https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'))
    metadata = json.loads(h.request_bytes(next(x['url'] for x in manifest['versions'] if x['id'] == target.minecraft)))
    profile = json.loads(h.request_bytes(f'https://meta.fabricmc.net/v2/versions/loader/{target.minecraft}/{target.loader_version}/profile/json'))
    cache = h.CACHE_DIR / 'client'
    classpath = []
    natives = game_dir / 'natives'
    natives.mkdir(parents=True, exist_ok=True)
    # Loader-provided versions override vanilla libraries (notably ASM).
    libraries = {}
    for library in metadata['libraries'] + profile['libraries']:
        parts = library['name'].split(':')
        key = tuple(parts[:2] + parts[3:])
        libraries[key] = library
    for library in libraries.values():
        if not allowed(library):
            continue
        artifact = library.get('downloads', {}).get('artifact')
        path = artifact['path'] if artifact else coordinate(library['name'])
        url = artifact['url'] if artifact else library.get('url', 'https://libraries.minecraft.net/') + path
        jar = h.download(url, cache / 'libraries' / path, artifact.get('sha1') if artifact else None)
        classpath.append(str(jar))
        # Modern LWJGL locates natives from classpath; extract as fallback too.
        if 'natives-linux' in path:
            with zipfile.ZipFile(jar) as archive:
                for name in archive.namelist():
                    if name.endswith('.so'):
                        (natives / Path(name).name).write_bytes(archive.read(name))
    client = metadata['downloads']['client']
    classpath.append(str(h.download(client['url'], cache / f'minecraft-{target.minecraft}.jar', client['sha1'])))
    assets = cache / 'assets'
    (assets / 'indexes').mkdir(parents=True, exist_ok=True)
    existing = Path.home() / '.gradle/caches/fabric-loom/assets/objects'
    if (assets / 'objects').is_symlink():
        (assets / 'objects').unlink()
    (assets / 'objects').mkdir(exist_ok=True)
    index = metadata['assetIndex']
    index_file = h.download(index['url'], assets / 'indexes' / (index['id'] + '.json'), index['sha1'])
    def asset(item):
        name, record = item
        digest = record['hash']
        relative = Path(digest[:2]) / digest
        destination = assets / 'objects' / relative
        if destination.exists():
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        cached = existing / relative
        if cached.exists():
            destination.symlink_to(cached)
        else:
            data = h.request_bytes('https://resources.download.minecraft.net/' + str(relative))
            if hashlib.sha1(data).hexdigest() != digest:
                raise RuntimeError('Asset hash mismatch: ' + name)
            destination.write_bytes(data)
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
        list(executor.map(asset, json.loads(index_file.read_text())['objects'].items()))
    return [h.java_executable(target), '-Xms256M', '-Xmx1400M',
            '--enable-native-access=ALL-UNNAMED', '-Djava.library.path=' + str(natives),
            '-cp', os.pathsep.join(classpath), profile['mainClass'],
            '--username', 'ConduitTest', '--version', target.minecraft,
            '--gameDir', str(game_dir), '--assetsDir', str(assets), '--assetIndex', index['id'],
            '--uuid', '5e26bd2957eb3a928d0597050a43c4ae', '--accessToken', '0',
            '--userType', 'legacy', '--versionType', 'release',
            '--width', '854', '--height', '480',
            '--quickPlayMultiplayer', f'127.0.0.1:{target.minecraft_port}']
