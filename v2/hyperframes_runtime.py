"""Pinned Windows x64 toolchain. Only 'install --fetch' may populate an empty download cache."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import urllib.request
import zipfile

from contracts import need, read, sha

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'runs/hyperframes'
LOCK = HERE / 'hyperframes-lock.json'
NPM = HERE / 'hyperframes-npm-lock.json'
GUARD = HERE / 'hyperframes-offline.cjs'
VERSION = '0.10.63'
ROOT = BASE / VERSION
CLI = Path('node_modules/hyperframes/bin/hyperframes.mjs')


def plain(path):
    """Reject links and Windows junctions before descending into a tree."""
    s = path.lstat()
    need(not (getattr(s, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
         and (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)), 'link or special file: ' + str(path))


def files(folder):
    plain(folder)
    for p in folder.iterdir():
        plain(p)
        if p.is_dir():
            yield from files(p)
        else:
            yield p


def tree(root):
    # Include transitive JS, browser DLLs, resources and installed package metadata.
    digests = {}
    for name in ('node_modules', 'chrome-headless-shell-win64'):
        for p in files(root / name):
            if p.name in ('chrome_debug.log', 'debug.log') and p.parent == root / 'chrome-headless-shell-win64':
                continue
            digests[p.relative_to(root).as_posix()] = sha(p)
    return hashlib.sha256(json.dumps(digests, sort_keys=True).encode()).hexdigest()


def locked():
    data = read(LOCK)
    need(data['version'] == VERSION and sha(NPM) == data['npmLock'], 'HyperFrames npm lock drift')
    packages = read(NPM)['packages']
    for name, version in packages['']['dependencies'].items():
        need(packages['node_modules/' + name]['version'] == version, 'npm version ' + name)
    need(packages['']['dependencies']['hyperframes'] == VERSION, 'CLI version')
    return data


def check_tree(digest, pins):
    # npm 11 can omit optional sharp-wasm32 + @emnapi/runtime + tslib on Win x64.
    # Pin both complete trees, including .package-lock.json. Never ignore a subtree.
    need(digest in (pins['treeSha256'], pins['treeWithoutSharpWasmSha256']), 'modified offline runtime')
    return digest


def verify(root=ROOT):
    data = locked()
    need(root.is_dir(), 'missing runtime, run hyperframes.py install')
    plain(root)
    plain(root / 'vendor')
    plain(root / 'package.json')
    need(read(root / 'package.json') == dict(read(NPM)['packages'][''], private=True), 'runtime package drift')
    pins = {k: v['sha256'] for k, v in data['tools'].items()}
    pins.update({'vendor/' + k: v['sha256'] for k, v in data['vendor'].items()})
    pins.update({CLI.as_posix(): data['cliSha256'], data['browser']['executable']: data['browser']['binary'],
                 'package-lock.json': data['npmLock']})
    for name, expected in pins.items():
        path = root / name
        plain(path)
        need(sha(path) == expected, 'offline lock: ' + name)
    need(read(root / 'node_modules/hyperframes/package.json')['version'] == VERSION, 'installed CLI version')
    return dict(data, installedTree=check_tree(tree(root), data))


def environment(root, work, audit=None):
    # No inherited NODE_OPTIONS, proxy, cloud keys, Puppeteer path or PRODUCER_* overrides.
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATHEXT', 'NUMBER_OF_PROCESSORS',
                                      'PROCESSOR_ARCHITECTURE', 'PROCESSOR_IDENTIFIER') if k in os.environ}
    for key, directory in dict(HOME='home', USERPROFILE='home', LOCALAPPDATA='local', APPDATA='app',
                               XDG_CACHE_HOME='cache', PUPPETEER_CACHE_DIR='puppeteer', TEMP='tmp', TMP='tmp',
                               HYPERFRAMES_MEDIA_HOME='media', HYPERFRAMES_EXTRACT_CACHE_DIR='extract').items():
        path = work / directory
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    env.update(PATH=os.pathsep.join([str(root), str(Path(env.get('SYSTEMROOT', '/')) / 'System32')]),
               CI='1', NO_COLOR='1', DO_NOT_TRACK='1', HF_NO_BROWSER='1', HYPERFRAMES_NO_UPDATE_CHECK='1',
               HYPERFRAMES_NO_TELEMETRY='1', HF_CLI_TELEMETRY_DISABLED='1', npm_config_offline='true',
               HYPERFRAMES_BROWSER_PATH=str(root / locked()['browser']['executable']),
               HYPERFRAMES_FFMPEG_PATH=str(root / 'ffmpeg.exe'), HYPERFRAMES_FFPROBE_PATH=str(root / 'ffprobe.exe'))
    if audit:
        env.update(NODE_OPTIONS='--require="' + GUARD.as_posix() + '"', GENAI_HF_AUDIT=str(audit))
    return env


def download(name, entry, fetch):
    dest = BASE / 'downloads' / name
    if not dest.exists():
        need(fetch, 'missing offline input ' + name + ' (install --fetch only during provisioning)')
        url = entry['url']
        need(url.startswith(('https://raw.githubusercontent.com/google/fonts/',
                             'https://storage.googleapis.com/chrome-for-testing-public/')), 'unexpected host')
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp) / name
            with urllib.request.urlopen(url, timeout=120) as response, staged.open('xb') as out:
                shutil.copyfileobj(response, out)
            need(sha(staged) == entry['sha256'], 'download hash ' + name)
            staged.replace(dest)
    plain(dest)
    need(sha(dest) == entry['sha256'], 'offline archive hash ' + name)
    return dest


def provision(stage, fetch):
    data = locked()
    cache = BASE / 'downloads'
    cache.mkdir(parents=True, exist_ok=True)
    for name, item in data['tools'].items():
        src = shutil.which(name)
        need(src and sha(src) == item['sha256'], 'install the pinned ' + item['version'] + ' on PATH first')
        shutil.copyfile(src, stage / name)
    browser = data['browser']
    with zipfile.ZipFile(download(browser['archive'], browser, fetch)) as archive:
        archive.extractall(stage)  # Exact SHA-256 before extraction.
    env = environment(stage, stage.parent / 'setup')
    node = stage / 'node.exe'
    cli = [node, Path(shutil.which('node.exe')).parent / 'node_modules/npm/bin/npm-cli.js']
    options = dict(cwd=stage, env=env, check=True)
    need(subprocess.check_output(cli + ['--version'], cwd=stage, env=env).strip().decode() == data['npmVersion'],
         'npm version, expected ' + data['npmVersion'])
    package = read(NPM)['packages']['']
    (stage / 'package.json').write_text(json.dumps(dict(package, private=True)), 'utf8')
    shutil.copyfile(NPM, stage / 'package-lock.json')
    if fetch:
        del env['npm_config_offline']
    subprocess.run(cli + ['ci', '--ignore-scripts', '--no-audit', '--no-fund', '--cache', cache / 'npm',
                           '--prefer-offline' if fetch else '--offline'], **options)
    vendor = stage / 'vendor'
    vendor.mkdir()
    for name, info in data['vendor'].items():
        dst = vendor / name
        if name == 'three.min.js':
            # r180 is ESM. Bundle the upstream entry as one pinned classic script, preserving notices.
            subprocess.run([node, 'node_modules/esbuild/bin/esbuild', 'node_modules/' + info['entry'],
                            '--bundle', '--format=iife', '--global-name=THREE', '--minify',
                            '--outfile=vendor/three.min.js'], **options)
        else:
            src = stage / 'node_modules' / info['entry'] if 'entry' in info else download(name, info, fetch)
            shutil.copyfile(src, dst)
        need(sha(dst) == info['sha256'], 'vendor hash ' + name)


def install(fetch=False):
    need(os.name == 'nt', 'this lock targets Windows x64')
    BASE.mkdir(exist_ok=True, parents=True)
    if not ROOT.exists():
        with tempfile.TemporaryDirectory(dir=BASE) as tmp:
            stage = Path(tmp) / VERSION
            stage.mkdir()
            provision(stage, fetch)
            data = verify(stage)
            stage.rename(ROOT)
    else:
        data = verify()
    print('Verified', VERSION, ROOT, data['installedTree'])
