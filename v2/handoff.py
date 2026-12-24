"""Optional file handoffs for one V0.2.1 job/variant. No agent runtime, network or model."""

import argparse
import contextlib
import datetime as dt
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import reference_guard as guard
from contracts import known, local, need, passed, permitted, read, save, sha, tick

ROLES = ('producer', 'director', 'audio', 'visual', 'qa-critic')
QA = ROLES[-1]
BUILD = ROLES[1:-1]
BOOK = 'handoff.json'
RUNS = Path(__file__).resolve().parents[1] / 'runs/v2'


def path_in(folder, name):
    """Reject redirects, non-portable names and output aliases before reading or writing."""
    path = local(folder, name)
    need(
        Path(name).as_posix() == name
        and ':' not in name
        and not path.is_symlink()
        and path.resolve() == path,
        'unsafe job path ' + name,
    )
    return path


def digests(folder, names):
    result = {}
    for name in sorted(set(names)):
        p = path_in(folder, name)
        need(p.is_file() and p.stat().st_size > 0, 'missing or empty ' + name)
        digest = sha(p)
        if p.suffix == '.json':
            need(read(p), 'empty JSON ' + name)
        elif p.suffix in ('.md', '.py', '.srt'):
            need(p.read_text('utf8').strip(), 'blank ' + name)
        result[name] = digest
    return result


def init(
    job,
    *,
    only=None,
    silent=False,
    mix_only=False,
    no_captions=False,
    reference=None,
    max_returns=2,
    authorization=None,
):
    need(only is None or only in ROLES, 'role')
    need(not (silent and (only == 'audio' or mix_only)), 'silent job has no audio')
    need(type(max_returns) is int and max_returns >= 0, 'return budget')
    need(max_returns <= 2 or known(authorization), 'higher budget needs explicit user authorization')
    if reference:
        guard.study(reference)  # ID only. The director creates the study later.
    roles = [only] if only else [r for r in ROLES if not (silent and r == 'audio')]
    return {
        'schema': 'handoff/1',
        'job': job.name,
        'roles': roles,
        'silent': silent,
        'voice': not (silent or mix_only),
        'captions': not (silent or no_captions or mix_only),
        'reference': reference,
        'maxReturns': max_returns,
        'authorization': authorization,
        'events': [],
    }


def load(job):
    doc = read(path_in(job, BOOK))
    signature = doc.pop('sha256')
    need(
        signature == guard.fingerprint(doc) and doc['schema'] == 'handoff/1' and doc['job'] == job.name,
        'changed handoff or wrong job',
    )
    return doc


def commit(job, doc):
    # Caller holds the exclusive writer lock. Readers see the old or the new complete JSON.
    with tempfile.NamedTemporaryFile(dir=job, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        save(temp, dict(doc, sha256=guard.fingerprint(doc)))
        temp.replace(path_in(job, BOOK))
    finally:
        temp.unlink(missing_ok=True)


def active(doc):
    """A return revokes the named stage and all its dependants. Keep every old receipt."""
    current = {}
    for event in doc['events']:
        if event['action'] == 'reject':
            for role in ROLES[ROLES.index(event['returnTo']) :]:
                current.pop(role, None)
        else:
            current[event['role']] = event
    return current


def count(doc, role):
    return sum(e.get('returnTo') == role for e in doc['events'])


def session_check(doc, role, session):
    need(known(session) and re.fullmatch(r'[A-Za-z0-9_/:.-]{1,160}', session), 'session id')
    for event in doc['events']:
        if role == QA or event['role'] == QA:
            need(
                event['session'].casefold() != session.casefold(),
                'qa-critic needs an independent session',
            )


def check(job, event):
    folder = path_in(job, event['work'])
    for name, digest in event['files'].items():
        p = path_in(folder, name)
        need(p.is_file() and sha(p) == digest, 'stale ' + event['role'] + ': ' + name)
    if event['role'] == 'producer':
        # The capability log can also bind a local sample. Do not accept a stale probe.
        evidence = read(folder / 'capability-log.json')
        proof = evidence.get('measured') if isinstance(evidence, dict) else None
        if isinstance(proof, dict) and 'path' in proof and 'sha256' in proof:
            sample = path_in(folder, proof['path'])
            need(sample.is_file() and sha(sample) == proof['sha256'], 'stale producer probe')
    if 'reference' in event:
        binding = event['reference']
        need(guard.snapshot(guard.study(binding['study'])) == binding, 'stale reference')


def verify(job, doc, role):
    """Before entering a role verify its prefix. After sealing, verify its own bytes too."""
    need(role in doc['roles'], 'inactive role ' + role)
    current = active(doc)
    for prior in doc['roles']:
        if prior == role and prior not in current:
            break
        need(prior in current, 'missing seal ' + prior)
        check(job, current[prior])
        if prior == role:
            break
    return current


def folder_of(job, event):
    return path_in(job, event['work'])


@contextlib.contextmanager
def studio_at(folder):
    # Use the trusted studio from this checkout. Never import a renderer from a job.
    import studio

    old = studio.root, studio.here
    try:
        with contextlib.chdir(folder):
            studio.root = folder
            yield studio
    finally:
        studio.root, studio.here = old


def audio_files(doc, current, job, folder):
    import sound

    config = read(folder / 'settings.json')
    spec = config['audio']
    need(spec and spec['rate'] == 48000, 'audio needs a 48 kHz mix')
    mix = sound.pcm(path_in(folder, 'mix.wav'))
    need(
        len(mix) == tick(config['seconds'], 48000) and spec['channels'] == (1 if mix.ndim == 1 else 2),
        'wrong mix duration or channels',
    )
    files = ['settings.json', 'mix.wav', *(s + '.wav' for s in spec['stems'])]
    if doc['captions']:
        need(config.get('subtitles'), 'missing captions')
    if config.get('subtitles'):
        files += list(sound.caption_files(config['subtitles']))
    if doc['voice']:
        lines = read(folder / 'lines.json')
        if 'director' in current:
            script = read(folder_of(job, current['director']) / 'lines.json')
            need(
                len(script) == len(lines)
                and all(
                    all(line.get(k) == v for k, v in row.items())
                    and sound.caption_text(line) == sound.caption_text(row)
                    for row, line in zip(script, lines)
                ),
                'audio changed the script',
            )
        with contextlib.chdir(folder):
            log = sound.recording(lines)
            need(log and log.get('takeSchema') == 1 and passed(log), 'unverified voice')
            sound._listen(log, 'listening.json')
        files += ['score.py', 'lines.json', 'listening.json', 'voice.json', 'speech.wav']
        for t in log['takes']:
            files.append(t['path'])
            if 'raw' in t:
                files.append(t['raw']['path'])
            if 'alignment' in t:
                files.append(t['id'] + '.mouth.json')
        if log['dictionaries'].get('job'):
            files.append('phoneme_dict.json')
    # Imported reactions, backing tracks and supporting files must travel with the mix too.
    rights = config['rights']
    need(set(files) - {'settings.json'} <= rights.keys(), 'missing audio provenance')
    for name, source in rights.items():
        permitted(source, 'internal')
        need(sha(path_in(folder, name)) == source['sha256'], 'stale score ' + name)
    return ['settings.json', *rights]


def visual_files(doc, current, job, folder):
    with studio_at(folder) as studio:
        studio.check_preview()
        studio.current()
        files = list(studio.inputs())
    revision = read(folder / 'revision.json')
    need(sha(folder / 'visual.mp4') == revision['visualHash'], 'stale visual')
    config = read(folder / 'settings.json')
    brief = read(folder / 'brief.json')
    if 'producer' in current:
        request = read(folder_of(job, current['producer']) / 'brief.json')
        for key in ('jobId', 'prompt', 'goal', 'required', 'acceptance', 'language', 'audience'):
            need(key not in request or brief.get(key) == request[key], 'changed brief ' + key)
        need(
            all(brief['profile'].get(k) == v for k, v in request.get('profile', {}).items()),
            'changed profile',
        )
        need(bool(config.get('audio')) != doc['silent'], 'audio routing mismatch')
    if 'director' in current:
        direction = current['director']
        need(sha(folder / 'storyboard.md') == direction['files']['storyboard.md'], 'changed storyboard')
        need(config.get('reference') == direction.get('reference'), 'reference binding')
    if 'audio' in current:
        audio = current['audio']
        audio_config = read(folder_of(job, audio) / 'settings.json')
        for k in ['audio', 'subtitles', 'cues']:
            need(config.get(k) == audio_config.get(k), 'changed sound plan ' + k)
        for name, digest in audio['files'].items():
            if name != 'settings.json':
                need(
                    name in files and sha(path_in(folder, name)) == digest, 'changed audio input ' + name
                )
                need(
                    config['rights'].get(name) == audio_config['rights'][name],
                    'changed audio provenance ' + name,
                )
    need(config.get('picture', 'scene.py') in files, 'missing visual source')
    if (folder / 'edl.json').exists():
        files.append('edl.json')
    return files + ['revision.json', 'visual.mp4', 'master.mp4']


def qa_files(folder, reject):
    with studio_at(folder) as studio:
        if not reject:
            studio.gate()  # remeasures, checks reference_guard and every approval hash
        elif read('technical.json').get('verdict') == 'FAIL':
            # A technical failure prevents creation of the artistic form. Reproduce it
            # against the sealed master without overwriting evidence or creating a PASS.
            technical = read('technical.json')
            need(technical.get('evidenceLevel') == 'VERIFIED', 'unverified technical failure')
            studio.current()
            try:
                studio.measure(recheck=True)
            except (ValueError, subprocess.CalledProcessError) as error:
                need(str(error) == technical['error'], 'different technical error')
                return ['master.mp4', 'technical.json']
            raise ValueError('technical failure not reproduced')
        else:
            observations = read('observations.json')
            need(studio.artistic(observations) == 'FAIL', 'reject needs observed FAIL')
            need(
                read('approval.json').get('verdict') == 'BLOCKED'
                and Path('artistic.md').read_text('utf8').startswith('# Artistic review\n\nFAIL\n'),
                'run studio review on the failed observations',
            )
            studio.technical()
            guard.package(folder, [*studio.inputs(), 'master.mp4', 'frames.jpg'], read('settings.json'))
    return [
        'master.mp4',
        'technical.json',
        'frames.jpg',
        'observations.json',
        'approval.json',
        'artistic.md',
    ]


def record(job, doc, role, session, *, work=None, to=None, reasons=()):
    need('delivery' not in active(doc), 'already delivered')
    session_check(doc, role, session)
    current = verify(job, doc, role)
    need(role not in current, 'already sealed; a return or a new job is required')
    if to:
        need(
            role == QA and to in BUILD and (to in current or doc['roles'] == [QA]),
            'invalid return target',
        )
        need(
            isinstance(reasons, (list, tuple))
            and reasons
            and all(
                known(r) and r.strip().casefold() not in ('fail', 'pass', 'blocked', '...', 'x')
                for r in reasons
            ),
            'specific reason required',
        )
        need(count(doc, to) < doc['maxReturns'], 'return budget exhausted for ' + to)
    if role == QA and 'visual' in current:
        target = current['visual']['work']
        need(work in (None, target), 'review the sealed master')
        work = target
    event = {
        'role': role,
        'action': 'reject' if to else 'seal',
        'session': session,
        'work': work or '.',
        'at': now(),
    }
    folder = folder_of(job, event)
    need(folder.is_dir(), 'missing work directory')
    if role == 'producer':
        brief = read(folder / 'brief.json')
        need(
            known(brief['prompt'])
            and known(brief['goal'])
            and isinstance(brief['required'], list)
            and brief['required']
            and all(map(known, brief['required'])),
            'producer brief',
        )
        if 'audio' in brief and len(doc['roles']) > 1:
            need(bool(brief['audio']) != doc['silent'], 'audio routing mismatch')
        files = ['brief.json', 'capability-log.json']
    elif role == 'director':
        files = ['fact-sheet.md', 'storyboard.md']
        if doc['voice']:
            lines = read(folder / 'lines.json')
            need(
                isinstance(lines, list)
                and lines
                and all(known(l['text']) and known(l['id']) for l in lines)
                and len({l['id'] for l in lines}) == len(lines),
                'director lines',
            )
            files.append('lines.json')
        if doc['reference']:
            study = guard.study(doc['reference'])
            event['reference'] = guard.snapshot(study)
            guard.footage_required(read(study / 'blueprint.json'))
    elif role == 'audio':
        files = audio_files(doc, current, job, folder)
    elif role == 'visual':
        files = visual_files(doc, current, job, folder)
    else:
        files = qa_files(folder, to)
        event.update(verdict='FAIL' if to else 'PASS', returnTo=to, issues=list(reasons))
        if to:
            event['failedChecks'] = (
                ['technical']
                if 'observations.json' not in files
                else [
                    key
                    for key, item in read(folder / 'observations.json')['checks'].items()
                    if item['verdict'] == 'FAIL'
                ]
            )
    event['files'] = digests(folder, files)
    # A reviewer of an earlier master cannot silently attest to different bytes.
    verify(job, doc, role)
    doc['events'].append(event)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def deliver(job, doc, session):
    """Publish a complete, independently reviewed internal variant, outside tracked v2/jobs."""
    current = verify(job, doc, QA)
    need(
        'producer' in current and QA in current and 'delivery' not in current,
        'delivery needs producer and QA PASS',
    )
    need(session == current['producer']['session'], 'only the producer can deliver')
    folder = folder_of(job, current['visual'])
    target = path_in(job, 'delivery')
    need(not target.exists(), 'delivery already exists')
    with studio_at(folder) as studio, tempfile.TemporaryDirectory(dir=job) as temp:
        # studio requires its destination under here/jobs. Copy trusted tools, never run job code.
        runner = Path(temp)
        for name in studio.tools_for(read('settings.json')):
            shutil.copyfile(studio.here / name, runner / name)
        studio.here = runner
        dest = runner / 'jobs' / job.name
        studio.deliver([folder], dest)
        [package] = dest.glob('revisions/*/variants/*')
        manifest = studio.verify(package)
        verify(job, doc, QA)
        need(
            manifest['status'] == 'DELIVERED'
            and manifest['master'] == current[QA]['files']['master.mp4'],
            'changed delivery',
        )
        relative = package.relative_to(dest)
        files = digests(package, [*manifest['files'], 'manifest.json'])
        dest.rename(target)
    doc['events'].append(
        {
            'role': 'delivery',
            'action': 'deliver',
            'session': session,
            'at': now(),
            'work': (Path('delivery') / relative).as_posix(),
            'files': files,
            'verdict': 'PASS',
        }
    )


def status(job, doc):
    current = active(doc)
    states = {}
    ready = True
    for role in [*doc['roles'], 'delivery']:
        if role == 'delivery' and len(doc['roles']) == 1:
            continue
        event = current.get(role)
        if event:
            check(job, event)
            states[role] = {
                'state': event.get('verdict', 'SEALED'),
                'session': event['session'],
                'work': event['work'],
                'sha256': guard.fingerprint(event['files']),
            }
        else:
            states[role] = {'state': 'READY' if ready else 'WAIT'}
            ready = False
    returns = [
        {k: e[k] for k in ('at', 'session', 'returnTo', 'issues', 'verdict')}
        for e in doc['events']
        if e['action'] == 'reject'
    ]
    if doc['roles'] == [QA] and returns and QA not in current:
        failure = doc['events'][-1]
        check(job, failure)
        states[QA] = {
            'state': 'FAIL',
            'work': failure['work'],
            'session': failure['session'],
            'sha256': guard.fingerprint(failure['files']),
        }
    return {
        'job': doc['job'],
        'roles': states,
        'maxReturns': doc['maxReturns'],
        'history': returns,
        'sha256': guard.fingerprint(doc),
    }


def run(job, action, **args):
    job = Path(job).absolute()
    need(
        job.is_dir() and job.resolve() == job and job.is_relative_to(RUNS) and job != RUNS,
        'job must be under runs/v2',
    )
    file = path_in(job, BOOK)
    if action == 'status' and not file.exists():
        return {'job': job.name, 'state': 'UNMANAGED'}
    if action in ('status', 'verify'):
        doc = load(job)
        if action == 'verify':
            role = args['role']
            if args.get('session') is not None:
                session_check(doc, role, args['session'])
            verify(job, doc, role)
            return {'verified': role, 'sha256': guard.fingerprint(doc)}
        return status(job, doc)
    lock = path_in(job, '.handoff.lock')
    with contextlib.ExitStack() as stack:
        lock.touch(exist_ok=False)
        stack.callback(lock.unlink, missing_ok=True)
        if action == 'init':
            need(not file.exists(), 'handoff already initialized')
            doc = init(job, **args)
        else:
            doc = load(job)
            if action == 'deliver':
                deliver(job, doc, **args)
            else:
                need(action in ('seal', 'reject'), 'unknown action')
                if action == 'reject':
                    need(args.get('to') in BUILD and args.get('role', QA) == QA, 'invalid return target')
                    args['role'] = QA
                else:
                    need(not (args.get('to') or args.get('reasons')), 'use reject for a failure')
                record(job, doc, **args)
        result = status(job, doc)
        commit(job, doc)
        return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--job', type=Path, default=Path.cwd(), help='job directory under runs/v2')
    sub = cli.add_subparsers(dest='action', required=True)
    start = sub.add_parser('init')
    start.add_argument('--only', choices=ROLES, help='single role, no automatic delivery')
    start.add_argument('--silent', action='store_true')
    start.add_argument('--mix-only', action='store_true', help='sound without narration')
    start.add_argument('--no-captions', action='store_true')
    start.add_argument('--reference', metavar='STUDY')
    start.add_argument('--max-returns', type=int, default=2)
    start.add_argument('--authorization', help='user authorization for a higher budget')
    sub.add_parser('status')
    preflight = sub.add_parser('verify')
    preflight.add_argument('role', choices=ROLES)
    preflight.add_argument('--session', help='check independence before opening the master')
    stamp = sub.add_parser('seal')
    stamp.add_argument('role', choices=ROLES)
    reject = sub.add_parser('reject')
    reject.set_defaults(role=QA)
    reject.add_argument('--to', choices=BUILD, required=True)
    reject.add_argument('--reason', dest='reasons', action='append', required=True)
    for parser in (stamp, reject):
        parser.add_argument(
            '--work', help='relative to job, defaults to job root or sealed visual folder for QA'
        )
    for parser in (stamp, reject, sub.add_parser('deliver')):
        parser.add_argument('--session', required=True)
    try:
        args = vars(cli.parse_args())
        result = run(**args)
        # Never relay another session's review history to a clean reviewer.
        if args.get('role') == QA and args['action'] in ('seal', 'reject'):
            result = result['history'][-1] if args['action'] == 'reject' else result['roles'][QA]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))


if __name__ == '__main__':
    main()
