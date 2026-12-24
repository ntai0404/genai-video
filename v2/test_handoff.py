"""File contracts on disposable jobs. Simulated observations never approve a real job."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import handoff as h
import numpy as np
import yaml
from contracts import read, save, sha
from scipy.io import wavfile
from test_support import accept, base, meta, plan, s, scratch, start


class RoleCards(unittest.TestCase):
    def test_five_cards_and_local_skill_targets(self):
        expected = {
            'producer': ['01-discover', '02-brief', '08-deliver'],
            'director': ['reference-study', '03-board'],
            'audio': ['05-audio', 'VieNeu.md'],
            'visual': ['04-shot', '06-revision', 'HyperFrames.md', 'Montage.md'],
            'qa-critic': ['07-qa'],
        }
        cards = {p.stem: p for p in (base / 'agents').glob('*.md')}
        self.assertEqual(set(cards), set(h.ROLES))
        for name, file in cards.items():
            with self.subTest(role=name):
                source = file.read_text('utf8')
                self.assertTrue(30 <= len(source.splitlines()) <= 60)
                self.assertTrue(source.startswith('---\n'))
                fields, body = source[4:].split('\n---\n', 1)
                card = yaml.safe_load(fields)
                self.assertEqual(card['name'], name)
                self.assertTrue(card['role'] and card['description'] and body.strip())
                for key in ['skills', 'inputs', 'outputs', 'writeScope', 'forbidden']:
                    values = card[key]
                    self.assertIsInstance(values, list)
                    self.assertTrue(values and all(isinstance(i, str) and i.strip() for i in values))
                self.assertEqual(card['skills'], expected[name])
                for skill in card['skills']:
                    path = base / skill if skill.endswith('.md') else base / 'skills' / skill / 'SKILL.md'
                    self.assertTrue(path.is_file(), str(path))


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.addCleanup(setattr, s, 'root', s.root)
        self.addCleanup(setattr, s, 'here', s.here)
        self.enterContext(patch.object(sys, 'path', sys.path.copy()))
        self.addCleanup(sys.modules.pop, 'scene', None)
        self.job = Path(tmp.name).resolve()
        os.chdir(self.job)
        self.enterContext(patch.object(h.guard, 'ROOT', self.job / 'reference'))
        self.book = self.job / h.BOOK

    def cmd(self, action, **kw):
        return h.run(self.job, action, **kw)

    def seal(self, role, work=None, session='maker'):
        return self.cmd('seal', role=role, session=session, work=work)

    def brief(self, **kw):
        self.cmd('init', **kw)
        d = self.job / 'intake'
        d.mkdir()
        save(
            d / 'brief.json',
            {'jobId': 'test', 'prompt': 'test mark', 'goal': 'motion', 'required': ['mark']},
        )
        save(d / 'capability-log.json', {'attempts': ['fixture']})
        return self.seal('producer', 'intake')

    def board(self, folder='board', voice=True):
        d = self.job / folder
        d.mkdir()
        (d / 'fact-sheet.md').write_text('unit test circle')
        (d / 'storyboard.md').write_text('circle moves right')
        if voice:
            save(d / 'lines.json', [{'id': 'a', 'text': 'Ba ô'}])
        return self.seal('director', folder)

    def render(self, name='render-r1'):
        plan(self.job / name)
        start()
        return self.seal('visual', name, session='renderer')

    def fail_art(self):
        s.qa()
        form = read('review-form.json')
        for name, check in form['checks'].items():
            check.update(
                verdict='FAIL' if name == 'brief' else 'PASS',
                evidenceLevel='VERIFIED',
                finding='fixture findings',
                frame=5,
            )
        save('observations.json', form)
        with self.assertRaisesRegex(ValueError, 'artistic FAIL'):
            s.judge()

    def reject(self, role='visual', reviewer='critic'):
        return self.cmd('reject', to=role, session=reviewer, reasons=['f5: fixture detail missing'])

    def test_chain_no_early_or_duplicate_seal(self):
        states = self.brief()['roles']
        self.assertEqual(states['director']['state'], 'READY')
        self.assertEqual(states['visual']['state'], 'WAIT')
        self.assertRegex(states['producer']['sha256'], '^[a-f0-9]{64}$')
        with self.assertRaisesRegex(ValueError, 'missing seal director'):
            self.cmd('verify', role='audio')
        with self.assertRaisesRegex(ValueError, 'already sealed'):
            self.seal('producer', 'intake')
        self.cmd('verify', role='director')
        self.board()
        self.assertEqual(self.cmd('verify', role='audio')['sha256'], read(self.book)['sha256'])
        self.assertEqual(self.cmd('status')['roles']['audio']['state'], 'READY')
        with self.assertRaisesRegex(ValueError, 'missing seal audio'):
            self.cmd('deliver', session='maker')

    def test_stale_board_behind_an_earlier_seal(self):
        self.brief()
        self.board()
        for name in ['intake/brief.json', 'board/lines.json', 'board/fact-sheet.md']:
            f = self.job / name
            original = f.read_bytes()
            f.write_bytes(original + b' ')
            with self.assertRaisesRegex(ValueError, 'stale'):
                self.cmd('verify', role='audio')
            with self.assertRaisesRegex(ValueError, 'stale'):
                self.cmd('status')
            f.write_bytes(original)

    def test_solo_script_no_automatic_delivery(self):
        self.cmd('init', only='director')
        states = self.board()['roles']
        self.assertEqual(list(states), ['director'])
        self.assertEqual(states['director']['state'], 'SEALED')
        with self.assertRaisesRegex(ValueError, 'inactive'):
            self.cmd('verify', role='audio')
        with self.assertRaisesRegex(ValueError, 'inactive'):
            self.cmd('deliver', session='maker')

    def test_silent_skips_voice_and_lines(self):
        self.brief(silent=True)
        states = self.board(voice=False)['roles']
        self.assertNotIn('audio', states)
        self.assertEqual(states['visual']['state'], 'READY')
        with self.assertRaisesRegex(ValueError, 'inactive role'):
            self.cmd('verify', role='audio')
        with self.assertRaisesRegex(ValueError, 'silent job'):
            h.init(self.job, only='audio', silent=True)

    def test_missing_and_blank_files_do_not_advance(self):
        self.cmd('init', only='director')
        before = sha(self.book)
        with self.assertRaises(FileNotFoundError):
            self.board(voice=False)
        save('board/lines.json', [{'id': 'a', 'text': ''}])
        with self.assertRaisesRegex(ValueError, 'director lines'):
            self.seal('director', 'board')
        save('board/lines.json', [{'id': 'a', 'text': 'a'}])
        Path('board/fact-sheet.md').write_text('   ')
        with self.assertRaisesRegex(ValueError, 'blank'):
            self.seal('director', 'board')
        self.assertEqual(before, sha(self.book))
        self.assertFalse((self.job / '.handoff.lock').exists())

    def test_lock_paths_and_ledger(self):
        self.cmd('init')
        lock = self.job / '.handoff.lock'
        lock.touch()
        with self.assertRaises(FileExistsError):
            self.seal('producer')
        self.assertTrue(lock.exists())
        lock.unlink()
        with self.assertRaisesRegex(ValueError, 'already initialized'):
            self.cmd('init')
        for name in ['../other', str(self.job), 'foo/../other', 'C:/outside', './intake']:
            with self.subTest(work=name), self.assertRaises(ValueError):
                self.seal('producer', name)
        save(self.book, dict(read(self.book), maxReturns=100))
        with self.assertRaisesRegex(ValueError, 'changed handoff'):
            self.cmd('verify', role='producer')

    def test_budget_requires_explicit_permission(self):
        for invalid in [-1, True, 2.5]:
            with self.assertRaisesRegex(ValueError, 'budget'):
                self.cmd('init', max_returns=invalid)
        with self.assertRaisesRegex(ValueError, 'authorization'):
            self.cmd('init', max_returns=3, authorization='UNKNOWN')
        self.cmd('init', max_returns=3, authorization='user requested three rounds in brief')
        self.assertEqual(self.cmd('status')['maxReturns'], 3)

    def test_session_identity_applies_to_both_verdicts(self):
        self.brief()
        for bad in ['unknown', '', '   ', 'x y']:
            with self.assertRaisesRegex(ValueError, 'session id'):
                self.seal('director', session=bad)
        with self.assertRaisesRegex(ValueError, 'independent session'):
            self.cmd('verify', role=h.QA, session='maker')
        with self.assertRaisesRegex(ValueError, 'independent session'):
            self.seal(h.QA, session='MAKER')
        with self.assertRaisesRegex(ValueError, 'independent session'):
            self.reject(reviewer='maker')

    def test_mismatched_route_and_tampered_capability_sample(self):
        self.cmd('init', silent=True)
        Path('probe.mp4').write_bytes(b'fixture')
        save('capability-log.json', {'measured': {'path': 'probe.mp4', 'sha256': sha('probe.mp4')}})
        brief = {'prompt': 'show shape', 'required': ['shape'], 'goal': 'follow', 'audio': True}
        save('brief.json', brief)
        with self.assertRaisesRegex(ValueError, 'audio routing mismatch'):
            self.seal('producer')
        save('brief.json', {**brief, 'audio': False})
        self.seal('producer')
        Path('probe.mp4').write_bytes(b'broken')
        with self.assertRaisesRegex(ValueError, 'stale producer probe'):
            self.cmd('verify', role='director')

    def test_reference_is_external_and_reverified(self):
        self.cmd('init', only='director', reference='test-ref')
        study = h.guard.study('test-ref')
        study.mkdir(parents=True)
        save(study / 'breakdown.json', {'frames': 10})
        records = {
            'study': study.name,
            'files': h.guard.file_map(study),
            'sources': ['a' * 64],
            'history': [],
        }
        save(
            study / 'blueprint.json',
            {
                'schema': 'reference-blueprint/1',
                'study': study.name,
                'quarantine': sorted(h.guard.hashes(records)),
            },
        )
        records['files'] = h.guard.file_map(study)
        save(study / 'quarantine.json', dict(records, seal=h.guard.fingerprint(records)))
        self.board()
        event = read(self.book)['events'][-1]
        self.assertEqual(event['reference']['blueprint'], sha(study / 'blueprint.json'))
        save(study / 'blueprint.json', {'frames': 11})
        with self.assertRaisesRegex(ValueError, 'reference evidence changed'):
            self.cmd('status')

    def test_mix_only_verifies_pcm_and_extra_sources(self):
        self.brief(mix_only=True)
        self.board(voice=False)
        # PCM format fixture, no model or microphone.
        pcm = np.zeros(48000, dtype=np.int16)
        pcm[300] = 900
        wavfile.write('mix.wav', 48000, pcm)
        Path('source.txt').write_text('fixture')
        audio = {'rate': 48000, 'stems': [], 'channels': 1}
        config = {
            'seconds': '1',
            'audio': audio,
            'rights': {'mix.wav': meta('mix.wav', kind='audio'), 'source.txt': meta('source.txt')},
        }
        save('settings.json', config)
        self.seal('audio')
        Path('source.txt').write_text('wrong')
        with self.assertRaisesRegex(ValueError, 'stale audio'):
            self.cmd('verify', role='visual')

    def test_speech_cannot_rewrite_text_or_add_wrong_caption(self):
        self.brief()
        self.board()
        wavfile.write('mix.wav', 48000, np.full(48000, 1234, dtype=np.int16))
        save(
            'settings.json',
            {
                'seconds': '1',
                'audio': {'rate': 48000, 'stems': [], 'channels': 1},
                'subtitles': {'mode': 'sidecar', 'path': 'vi.srt'},
            },
        )
        for line in [{'id': 'a', 'text': 'Hai ô'}, {'id': 'a', 'text': 'Ba ô', 'caption': 'Bốn ô'}]:
            save('lines.json', [line])
            with self.assertRaisesRegex(ValueError, 'audio changed the script'):
                self.seal('audio')

    def test_return_budget_and_only_dependants_revoked(self):
        # Isolate state transitions. Native reviews and delivery run in the tests below.
        self.brief()
        self.board()
        for i in range(3):
            work = self.job / f'v{i}'
            work.mkdir()
            (work / 'master.mp4').write_bytes(bytes([i]))
            save(work / 'observations.json', {'checks': {'audio': {'verdict': 'FAIL'}}})
            with (
                patch.object(h, 'audio_files', return_value=['master.mp4']),
                patch.object(h, 'visual_files', return_value=['master.mp4']),
                patch.object(h, 'qa_files', return_value=['observations.json']),
            ):
                self.seal('audio', work.name)
                self.seal('visual', work.name, session='artist')
                if i == 2:
                    before = sha(self.book)
                    with self.assertRaisesRegex(ValueError, 'budget exhausted for audio'):
                        self.reject('audio', 'critic-3')
                    self.assertEqual(before, sha(self.book))
                    state = self.reject('director', 'critic-3')
                    self.assertEqual(state['roles']['director']['state'], 'READY')
                    self.assertEqual(state['roles']['audio']['state'], 'WAIT')
                    break
                state = self.reject('audio', f'critic-{i}')
                self.assertEqual(state['roles']['audio']['state'], 'READY')
                self.assertEqual(state['roles']['director']['state'], 'SEALED')
                self.assertEqual(state['roles']['visual']['state'], 'WAIT')
                self.assertEqual(len(state['history']), i + 1)
                self.assertEqual(state['history'][-1]['returnTo'], 'audio')
                with self.assertRaisesRegex(ValueError, 'independent session'):
                    self.seal('audio', work.name, session=f'critic-{i}')
                with self.assertRaisesRegex(ValueError, 'independent session'):
                    self.reject('audio', f'critic-{i}')
        self.assertEqual(h.count(h.load(self.job), 'audio'), 2)

    def test_real_studio_failure_and_repair(self):
        self.brief(silent=True)
        self.board(voice=False)
        self.render()
        self.fail_art()
        with self.assertRaisesRegex(ValueError, 'independent session'):
            self.reject(reviewer='renderer')
        with self.assertRaisesRegex(ValueError, 'invalid return target'):
            self.reject('audio')
        with self.assertRaisesRegex(ValueError, 'specific reason'):
            self.cmd('reject', session='critic', to='visual', reasons=[' '])
        state = self.reject()
        self.assertEqual(state['history'][0]['verdict'], 'FAIL')
        self.assertEqual(read(self.book)['events'][-1]['failedChecks'], ['brief'])
        self.assertEqual(state['roles']['visual']['state'], 'READY')
        with self.assertRaisesRegex(ValueError, 'missing seal visual'):
            self.cmd('deliver', session='maker')
        self.render('render-r2')
        accept()
        with self.assertRaisesRegex(ValueError, 'observed FAIL'):
            self.reject(reviewer='fresh')
        self.seal(h.QA, session='fresh')
        with self.assertRaisesRegex(ValueError, 'only the producer'):
            self.cmd('deliver', session='fresh')
        state = self.cmd('deliver', session='maker')
        self.assertEqual(state['roles']['delivery']['state'], 'PASS')
        package = self.job / state['roles']['delivery']['work']
        self.assertEqual(s.verify(package)['master'], sha('master.mp4'))
        with self.assertRaises(ValueError):
            self.cmd('deliver', session='maker')
        (package / 'master.mp4').write_bytes(b'modified')
        with self.assertRaisesRegex(ValueError, 'stale delivery'):
            self.cmd('status')

    def test_reproduced_technical_failure_needs_no_fabricated_art_review(self):
        self.brief(silent=True)
        self.board(voice=False)
        cfg = plan(self.job / 'bad-rate')
        save('settings.json', {**cfg, 'minimumKbps': 1_000_000})
        start()
        self.seal('visual', 'bad-rate')
        with self.assertRaisesRegex(ValueError, 'bitrate'):
            s.qa()
        actual = read('technical.json')
        save('technical.json', {**actual, 'error': 'a different problem'})
        with self.assertRaisesRegex(ValueError, 'different technical error'):
            self.reject()
        save('technical.json', actual)
        self.reject()
        self.assertEqual(read(self.book)['events'][-1]['failedChecks'], ['technical'])
        self.assertFalse(Path('approval.json').exists())

    def test_solo_qa_can_return_findings_but_never_deliver(self):
        self.cmd('init', only=h.QA)
        plan(self.job / 'ready')
        start()
        self.fail_art()
        state = self.cmd(
            'reject', session='independent', work='ready', to='director', reasons=['check framing f0']
        )
        self.assertEqual(state['roles'][h.QA]['state'], 'FAIL')
        self.assertEqual(state['history'][0]['returnTo'], 'director')
        with self.assertRaisesRegex(ValueError, 'QA PASS'):
            self.cmd('deliver', session='independent')

    def test_cannot_relabel_a_sealed_storyboard(self):
        self.brief(silent=True)
        self.board(voice=False)
        plan(self.job / 'redraw')
        Path('storyboard.md').write_text('a different board')
        start()
        with self.assertRaisesRegex(ValueError, 'changed storyboard'):
            self.seal('visual', 'redraw')

    def test_no_delivery_on_missing_or_altered_qa(self):
        self.brief(silent=True)
        self.board(voice=False)
        self.render()
        self.cmd('verify', role=h.QA)
        with self.assertRaisesRegex(ValueError, 'QA PASS'):
            self.cmd('deliver', session='maker')
        accept()
        self.seal(h.QA, session='qa')
        Path('observations.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'stale qa-critic'):
            self.cmd('deliver', session='maker')
        self.assertFalse((self.job / 'delivery').exists())

    def test_legacy_job_still_passes_without_ledger(self):
        old = self.job / 'old'
        plan(old)
        start()
        accept()
        before = s.inventory(old)
        self.assertEqual(h.run(old, 'status')['state'], 'UNMANAGED')
        self.assertEqual(sha('master.mp4'), s.gate()['master'])
        self.assertEqual(s.inventory(old), before)
        self.assertFalse((old / h.BOOK).exists())


if __name__ == '__main__':
    unittest.main()
