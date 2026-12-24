"""Reference media are private study inputs. Only load media tools for active banks."""
import base64
import hashlib
import json
from pathlib import Path
import re

from contracts import local, need, read, sha

# Also find the live deny lists when studio is run from a tools/ copy in runs/.
PROJECT = next((p for p in Path(__file__).resolve().parents if (p/'v2/studio.py').is_file()), None)
ROOT = PROJECT/'runs/reference' if PROJECT else None
HEX = re.compile('[0-9a-f]{64}')
ID = re.compile('[a-z0-9]+(?:-[a-z0-9]+)*')


def study(name):
    need(ROOT is not None and isinstance(name, str) and len(name) <= 64 and ID.fullmatch(name)
         and not Path(name).is_reserved(), 'reference study id')
    check_root()
    folder = local(ROOT, name)
    need(not folder.is_symlink() and folder.resolve() == ROOT.resolve()/name, 'reference folder')
    return folder


def check_root():
    need(ROOT.resolve() == ROOT.absolute() and not ROOT.is_symlink(), 'reference storage redirected')


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     allow_nan=False, separators=(',', ':')).encode()).hexdigest()


def file_map(folder):
    files = {}
    for p in folder.rglob('*'):
        need(not p.is_symlink() and p.resolve() == p.absolute(), 'reference link')
        if p.is_file() and p != folder/'quarantine.json':
            files[p.relative_to(folder).as_posix()] = sha(p)
    return files


def ledger(folder, *, full=False):
    path = folder/'quarantine.json'
    need(path.is_file() and not path.is_symlink(), 'reference quarantine incomplete '+folder.name)
    record = read(path)
    seal = record.pop('seal', None)
    need(record.get('study') == folder.name and seal == fingerprint(record)
         and record['sources'] and record['files'].get('breakdown.json'), 'reference quarantine corrupted')
    if full:
        need(file_map(folder) == record['files'], 'reference evidence changed')
    return record


def hashes(record):
    return set(record['sources']) | set(record['files'].values()) | set(record['history'])


def snapshot(folder):
    record = ledger(folder, full=True)
    need('blueprint.json' in record['files'], 'complete the reference review before binding')
    bp = read(folder/'blueprint.json')
    expected = hashes(record) - {record['files']['blueprint.json']}
    need(bp.get('schema') == 'reference-blueprint/1' and bp.get('quarantine') == sorted(expected)
         and bp['study'] == folder.name, 'reference blueprint quarantine')
    return dict(study=folder.name, blueprint=record['files']['blueprint.json'],
                quarantine=sorted(hashes(record) | {sha(folder/'quarantine.json')}))


class Denied(set):
    def __init__(self):
        super().__init__()
        self.banks = {}


def forbidden(config=None):
    """Inspect the live library even if a caller drops the reference binding."""
    denied = Denied()
    linked = None
    if config is not None and 'reference' in config:
        linked = config['reference']
        need(isinstance(linked, dict) and set(linked) == {'study','blueprint','quarantine'}
             and isinstance(linked['study'], str) and ID.fullmatch(linked['study'])
             and isinstance(linked['quarantine'], list)
             and len(linked['quarantine']) >= 3 and linked['blueprint'] in linked['quarantine']
             and all(isinstance(h,str) and HEX.fullmatch(h) for h in linked['quarantine'])
             and linked['quarantine'] == sorted(set(linked['quarantine'])), 'reference quarantine binding')
        denied.update(linked['quarantine'])
    if ROOT is not None:
        check_root()
        if linked:
            need(linked == snapshot(study(linked['study'])), 'reference changed, bind and preview again')
        if ROOT.is_dir():
            for folder in ROOT.iterdir():
                if folder.is_dir() and not folder.name.startswith('.'):
                    entry = study(folder.name)
                    record = ledger(entry)
                    denied.update(hashes(record))
                    denied.add(sha(entry/'quarantine.json'))
                    for filename,digest in record['files'].items():
                        if filename.endswith('.npz') and digest not in denied.banks:
                            path = local(entry,filename)
                            need(not path.is_symlink() and sha(path)==digest, 'reference feature bank changed')
                            denied.banks[digest] = path
    return denied


def metadata(data, denied):
    # Includes parentHash and multi-parent EDL lineages, regardless of claimed channel.
    if denied:
        text = json.dumps(data, ensure_ascii=False)
        values = re.findall('[a-f0-9]{64}', text.lower())
        need(denied.isdisjoint(values), 'reference quarantine in provenance')
        embedded(text.encode(), denied)


def embedded(data, denied):
    # Catch data URLs and base64 literals in authoring files, including renamed images.
    for payload in re.findall(rb'[A-Za-z0-9+/]{128,}={0,2}', data):
        try:
            decoded = base64.b64decode(payload, validate=True)
        except ValueError:
            continue
        need(hashlib.sha256(decoded).hexdigest() not in denied, 'embedded reference quarantine')
    normalized = data.replace(b'\\', b'/').lower()
    need(not re.search(rb'runs/+reference/+[a-z0-9]+(?:-[a-z0-9]+)*/',normalized),
         'reference quarantine path')


def check_file(path, digest, denied):
    need(digest not in denied and (ROOT is None or not path.resolve().is_relative_to(ROOT.resolve())),
         'reference quarantine file '+path.name)
    if not denied:
        return
    suffix = path.suffix.casefold()
    with path.open('rb') as source:
        header = source.read(12)
    if header.startswith((b'\xff\xd8\xff', b'\x89PNG', b'GIF8', b'RIFF', b'\x1aE\xdf\xa3',
                          b'fLaC', b'ID3', b'OggS')) or header[4:8] == b'ftyp' or suffix in (
            '.mp4','.mov','.m4v','.webm','.mkv','.avi','.wav','.m4a','.flac','.mp3','.aac',
            '.png','.jpg','.jpeg','.webp','.bmp','.gif'):
        if denied.banks:
            from reference_match import check_media
            check_media(path.resolve(),digest,tuple((p,h) for h,p in denied.banks.items()))
    elif suffix in ('.html','.htm','.svg','.css','.js','.mjs','.py','.json','.txt','.md','.xml','.srt','.vtt'):
        embedded(path.read_bytes(),denied)
    elif header.startswith(b'PK\x03\x04'):
        import zipfile
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                if not member.is_dir():
                    with archive.open(member) as f:
                        need(hashlib.file_digest(f,'sha256').hexdigest() not in denied,
                             'archived reference quarantine')


def manifest(folder, rows, config=None):
    denied = forbidden(config)
    if denied:
        metadata(rows, denied)
        for row in rows:
            p = local(folder,row['path'])
            if p.is_file():
                check_file(p,sha(p),denied)


def declarations(folder, config):
    denied = forbidden(config)
    if denied:
        metadata(config.get('rights', {}), denied)
        for name in config.get('rights', {}):
            p = local(folder, name)
            if p.is_file():
                check_file(p, sha(p), denied)
    return denied


def package(folder, files, config):
    """Check before copying, then again on the real staged bytes, including tools and master."""
    denied = forbidden(config)
    if denied:
        for name in files:
            p = local(folder, name)
            need(p.is_file(),'missing package input '+name)
            check_file(p, sha(p), denied)
        metadata(read(folder/'asset-manifest.json')['assets'], denied)
        metadata(config.get('rights', {}), denied)
