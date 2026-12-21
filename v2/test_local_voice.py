"""Offline contract tests. The default suite does not install an SDK, models or Rhubarb."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile

from contracts import read, save, sha
import local_voice as voice
import sound
import voice_profiles as profiles

PINS = {'fixture': 'pinned'}
PRESETS = {'Mai Anh', 'Quốc Tuấn', 'Thái Sơn'}


class Engine:
    def __init__(self):
        self.engine = SimpleNamespace(babble_retries=9, denoiser=object())
        self.calls = []
        self.fail = None

    def infer(self, text, **kw):
        self.calls.append((text, self.engine.babble_retries, kw))
        if text == self.fail:
            raise ValueError('synthesis failed')
        return np.sin(np.arange(9600) * (.03 * len(self.calls))).astype(np.float32) * 2

    def encode_reference(self, path, denoise):
        assert denoise and Path(path).is_file()
        return np.ones(192), np.ones((10, 16), dtype=int)


class VoiceTests(unittest.TestCase):
    def setUp(self):
        scratch = voice.PROJECT / 'runs/v2'
        scratch.mkdir(parents=True, exist_ok=True)
        folder = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.tts = Engine()
        self.lines = [dict(id='a', text='Tên Pixel mới.', voice='Mai Anh', at=0),
                      dict(id='b', text='Một lát nữa thôi.', voice='Quốc Tuấn', at=.3)]
        save('lines.json', self.lines)
        normalizer = SimpleNamespace(normalize=lambda word, punc_norm: word.replace('YouTube', 'you tube'))
        self.enterContext(patch.dict(sys.modules, {
            'vieneu_utils.phonemize_text': SimpleNamespace(
                _get_normalizer=lambda: normalizer,
                phonemize_text_with_emotions=lambda text, phoneme_dict=None: next(
                    (v for k, v in (phoneme_dict or {}).items() if k in text.lower().split()), text)),
            'vieneu.v3turbo': SimpleNamespace(normalize_to_chunks_v3_with_gaps=lambda text, max_chars: ([text], []))
        }))

    def run_voice(self, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            voice.record(self.tts, PRESETS, {}, PINS, **kw)
        return read('voice.json')

    def test_defaults_and_multi_speaker_pcm(self):
        log = self.run_voice()
        self.assertEqual([k[2]['voice'] for k in self.tts.calls], ['Mai Anh', 'Quốc Tuấn'])
        self.assertEqual(log['script'], sha('lines.json'))
        self.assertEqual(log['sha256'], sha(log['sample']))
        for t in log['takes']:
            rate, pcm = wavfile.read(t['path'])
            self.assertEqual((rate, pcm.dtype, pcm.shape), (48000, np.int16, (t['samples'],)))
            # The original peak contract is retained on the stored, unmastered take.
            self.assertEqual(np.max(np.abs(wavfile.read(t['raw']['path'])[1])), 24000)
            self.assertEqual(np.max(np.abs(pcm)), t['pcmPeak'])
            self.assertLessEqual(t['after']['truePeakDbtp'], -2)
            self.assertEqual(t['settings'], voice.DEFAULTS)
            self.assertEqual(t['sha256'], sha(t['path']))
        self.assertEqual(sound.recording(self.lines), log)
        with self.assertRaises(ValueError):
            self.run_voice()

    def test_controls_and_dictionary_precedence(self):
        self.lines[0].update(temperature=.61, top_p=.87, top_k=16, repetition_penalty=1.07,
                             babble_retries=0, speed=1, phoneme_dict={'Pixel': 'line'})
        save('lines.json', self.lines)
        save('shared.json', {'pixel': 'common', 'YouTube': 'test'})
        save('phoneme_dict.json', {'PIXEL': 'job'})
        log = self.run_voice(shared=Path('shared.json'))
        a, b = self.tts.calls
        self.assertEqual((a[1], b[1], self.tts.engine.babble_retries), (0, 2, 9))
        self.assertEqual(a[2], dict(temperature=.61, top_p=.87, top_k=16, repetition_penalty=1.07,
                                    voice='Mai Anh', phoneme_dict={'pixel': 'line', 'you tube': 'test'}))
        self.assertEqual(b[2]['phoneme_dict']['pixel'], 'job')
        self.assertTrue(log['takes'][0]['dictionaryChanged'])
        self.assertEqual(log['dictionaries']['shared'], sha('shared.json'))

    def test_bad_parameters(self):
        for k, v in [('speed', True), ('speed', 1.01), ('style', None), ('top_k', 3.5),
                     ('top_p', 0), ('top_p', 1.2), ('top_p', float('nan')), ('temperature', -1),
                     ('temperature', '0'), ('top_k', -2), ('repetition_penalty', 0),
                     ('babble_retries', -1), ('babble_retries', False)]:
            with self.subTest(k=k, v=v), self.assertRaises(ValueError):
                voice.controls({k: v})
        for bad in [None, ['a'], {'': 'x'}, {'word': ''}, {'a': 1}, {'A': 'foo', 'a': 'bar'}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                voice.dictionary(bad)

    def test_id_and_input_contract(self):
        for change in [dict(id='A'), dict(id='../a'), dict(id='music'), dict(id='speech'), dict(id='reactions'),
                       dict(voice='missing'), dict(text='')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                voice.validate([self.lines[0], dict(self.lines[1], **change)], PRESETS)
        Path('a.wav').write_bytes(b'preexisting')
        with self.assertRaises(ValueError):
            self.run_voice()
        self.assertEqual(Path('a.wav').read_bytes(), b'preexisting')

    def test_casting_flags_follow_the_marked_table(self):
        self.assertEqual(voice.flagged(), {'Thùy Dung', 'Quang Sơn', 'Thái Sơn', 'Thanh Bình', 'Minh Triết'})
        self.lines[0]['voice'] = 'Thái Sơn'
        save('lines.json', self.lines)
        with contextlib.redirect_stderr(io.StringIO()) as out:
            log = self.run_voice()
        self.assertIn('Thái Sơn †', out.getvalue())
        self.assertIn('Thái Sơn †', log['takes'][0]['warnings'][0])
        self.assertFalse(log['takes'][1]['warnings'])

    def test_list_stdout_is_usable_verbatim(self):
        self.tts.list_preset_voices = lambda: [('label', 'Quốc Tuấn'), ('label', 'Thái Sơn')]
        self.tts.close = lambda: None
        with patch.object(sys, 'argv', ['local_voice.py', '--list']), \
             patch.object(voice, 'verify_models', return_value=PINS), \
             patch.object(voice, 'load_tts', return_value=self.tts), \
             patch.object(voice, 'library', return_value={'Giọng thử': None}), \
             contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()):
            voice.main()
        self.assertEqual(stdout.getvalue().splitlines(), ['Quốc Tuấn', 'Thái Sơn', 'Giọng thử'])

    def test_selective_retry_and_trace(self):
        old = self.run_voice()
        old_digest = sha('voice.json')
        self.lines[0]['text'] = 'Đọc lại từ đầu.'
        save('lines.json', self.lines)
        log = self.run_voice(retry=['a'])
        self.assertEqual([k['id'] for k in log['takes']], ['a', 'b'])
        self.assertEqual(log['takes'][1], old['takes'][1])
        self.assertEqual(log['sha256'], sha('a.wav'))
        self.assertNotEqual(log['sha256'], old['sha256'])
        self.assertEqual(log['calls'], 1)
        history = Path(log['history'][0]['archive'])
        self.assertEqual(sha(history / 'voice.json'), old_digest)
        self.assertEqual(sha(history / 'a.wav'), old['sha256'])
        self.assertEqual(sha(history / 'a.raw.wav'), old['takes'][0]['raw']['sha256'])
        self.assertFalse((history / 'b.wav').exists())
        self.assertEqual(sound.recording(self.lines), log)

    def test_retry_realigns_previously_aligned_audio(self):
        def align(wav):
            dest = wav.with_suffix('.mouth.json')
            save(dest, dict(source=sha(wav)))
            return sha(dest)
        exe = Path('rhubarb.exe')
        exe.write_bytes(b'stub')
        with patch.multiple(voice, LIP=exe, LIP_SHA=sha(exe), timing=align):
            old = self.run_voice(align=True)
            new = self.run_voice(retry=['a'])
        self.assertNotEqual(old['takes'][0]['alignment'], new['takes'][0]['alignment'])
        self.assertEqual(old['takes'][1], new['takes'][1])
        self.assertEqual(read('a.mouth.json')['source'], sha('a.wav'))
        save('a.mouth.json', {'source': 'stale'})
        with self.assertRaises(ValueError):
            self.run_voice(retry=['a'])
        with self.assertRaises(ValueError):
            sound.recording(self.lines)

    def test_mastering_preqa_and_take_integrity(self):
        self.lines[0].update(text='Mưa đang rơi ở đây.', caption='Mưa!', maxSeconds=.27)
        save('lines.json',self.lines)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            log = self.run_voice()
        a = log['takes'][0]
        self.assertIn('PRE-QA a',err.getvalue())
        self.assertIn('FAST_OR_MISSING_WORDS',a['flags'])
        self.assertEqual(self.tts.calls[0][0], self.lines[0]['text'])
        self.assertEqual(a['samples'],12960)
        self.assertGreater(a['timeStretch'],1)
        self.lines[0]['maxSeconds']=.28
        save('lines.json',self.lines)
        with self.assertRaisesRegex(ValueError,'changed duration, retry a'):
            self.run_voice(retry=['b'])
        self.lines[0]['maxSeconds']=.27
        save('lines.json',self.lines)
        Path('a.raw.wav').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'raw take'):
            self.run_voice(retry=['a'])
        with self.assertRaisesRegex(ValueError,'raw take'):
            sound.recording(self.lines)

    def test_overflow_does_not_publish_partial_take(self):
        self.lines[1]['maxSeconds']=.1
        save('lines.json',self.lines)
        with self.assertRaisesRegex(ValueError,r'b exceeds slot by \d+\.\d+s'):
            self.run_voice()
        self.assertEqual(list(Path('.').glob('*.wav')),[])
        self.assertFalse(Path('voice.json').exists())

    def test_retry_rejects_unselected_drift_and_bad_ids(self):
        with self.assertRaises(ValueError):
            self.run_voice(retry=['a'])
        self.run_voice()
        digest = sha('voice.json')
        for retry in (['none'], ['a', 'a']):
            with self.assertRaises(ValueError):
                self.run_voice(retry=retry)
        for change in [dict(text='new'), dict(top_k=4), dict(voice='Mai Anh'), dict(phoneme_dict={'một': 'p'})]:
            save('lines.json', [self.lines[0], dict(self.lines[1], **change)])
            with self.assertRaises(ValueError):
                self.run_voice(retry=['a'])
        self.assertEqual(sha('voice.json'), digest)
        self.assertEqual(len(self.tts.calls), 2)

    def test_dictionary_change_only_replaces_affected_takes(self):
        first = self.run_voice()
        save('phoneme_dict.json', {'pixel': 'new'})
        log = self.run_voice(retry=['a'])
        self.assertEqual(log['takes'][1], first['takes'][1])
        self.assertEqual(log['takes'][0]['phonemes'], ['new'])
        self.assertEqual(log['dictionaries']['job'], sha('phoneme_dict.json'))
        save('phoneme_dict.json', {'pixel': 'new', 'một': 'affected'})
        with self.assertRaisesRegex(ValueError, 'retry b'):
            self.run_voice(retry=['a'])

    def test_failed_batch_does_not_publish(self):
        self.run_voice()
        files = ['a.wav', 'b.wav', 'voice.json']
        before = list(map(sha, files))
        self.tts.fail = self.lines[1]['text']
        with self.assertRaisesRegex(ValueError, 'synthesis failed'):
            self.run_voice(retry=['a', 'b'])
        self.assertEqual(list(map(sha, files)), before)
        self.assertEqual(self.tts.engine.babble_retries, 9)
        self.assertFalse(voice.HISTORY.exists())

    def test_publish_rollback(self):
        self.run_voice()
        files = ['a.wav', 'b.wav', 'voice.json']
        before = list(map(sha, files))
        replace = Path.replace
        def fail_last(staged, dest):
            if dest.name == 'voice.json':
                raise PermissionError('locked')
            return replace(staged, dest)
        with patch.object(Path, 'replace', fail_last), self.assertRaises(PermissionError):
            self.run_voice(retry=['a', 'b'])
        self.assertEqual(list(map(sha, files)), before)

    def test_no_silent_invalid_or_stereo_takes(self):
        for invalid in (np.zeros(20), np.array([np.nan]), np.zeros(0), np.ones((2, 20))):
            with patch.object(self.tts, 'infer', return_value=invalid), self.assertRaises(ValueError):
                self.run_voice()
            self.assertFalse(Path('a.wav').exists())
            self.assertFalse(voice.LOG.exists())

    def test_sealed_revision_and_corruption(self):
        self.run_voice()
        Path('b.wav').write_bytes(b'modified')
        with self.assertRaisesRegex(ValueError, 'changed take'):
            self.run_voice(retry=['a'])
        with self.assertRaisesRegex(ValueError, 'stale voice'):
            sound.recording(self.lines)
        Path('preview.json').touch()
        with self.assertRaisesRegex(ValueError, 'working revision'):
            self.run_voice(retry=['b'])

    def test_mix_checks_script_and_dictionary_before_writing(self):
        save('phoneme_dict.json', {'A': 'a'})
        self.run_voice()
        save('phoneme_dict.json', {'A': 'b'})
        with self.assertRaisesRegex(ValueError, 'dictionary'):
            sound.mix(dict(seconds='1'), self.lines, np.zeros(48000), np.zeros(48000), [], {})
        self.assertFalse(Path('vi.srt').exists())
        save('lines.json', self.lines[::-1])
        with self.assertRaisesRegex(ValueError, 'script'):
            sound.recording(self.lines)
        save('voice.json', dict(version='legacy'))
        self.assertEqual(sound.recording(self.lines), dict(version='legacy'))

    def test_legacy_log_can_be_retried_on_same_script(self):
        log = self.run_voice()
        for take in log['takes']:
            Path(take['raw']['path']).unlink()  # legacy logs had no raw companion files
            for k in list(take):
                if k not in {'path', 'voice', 'samples', 'sha256'}:
                    take.pop(k)
        save('voice.json', log)
        new = self.run_voice(retry=['b'])
        self.assertEqual([t['id'] for t in new['takes']], ['a', 'b'])
        self.assertEqual(sound.recording(self.lines), new)

    def test_model_pin_and_offline_verification(self):
        root = Path('hub')
        model = root / 'models--org--tts/snapshots/hash/denoiser.onnx'
        model.parent.mkdir(parents=True)
        ref = root / 'models--org--tts/refs/main'
        ref.parent.mkdir()
        ref.write_text('hash')
        model.write_bytes(b'weights')
        lock = Path('lock.json')
        save(lock, [['org/tts', 'hash', 'denoiser.onnx', 7, sha(model)]])
        with patch.multiple(voice, LOCK=lock, HUB=root), patch.object(voice.sp, 'run') as download:
            self.assertEqual(voice.verify_models(cloning=True), {'org/tts': 'hash'})
            model.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                voice.verify_models(cloning=True)
            model.unlink()
            with self.assertRaisesRegex(ValueError, 'missing denoiser'):
                voice.verify_models(cloning=True)
            download.assert_not_called()
        rows = {r[2]: r for r in read(voice.LOCK)}
        for name in ('denoiser.onnx', 'speaker_encoder.onnx'):
            self.assertEqual(rows[name][1], 'b5daee790bf7f94da74232259b4d8388dd2b80a7')
            self.assertRegex(rows[name][-1], r'^[0-9a-f]{64}$')

    def reference(self):
        audio = Path('authorized.wav')
        wavfile.write(audio, 48000, np.full(48000, 3000, dtype=np.int16))
        sf = SimpleNamespace(info=lambda path: SimpleNamespace(duration=1., channels=1),
                             read=lambda path, **kwargs: (np.ones((48000, 1)), 48000))
        self.enterContext(patch.dict(sys.modules, {'soundfile': sf}))
        meta = dict(source='synthetic test', entity='fictional voice', edition='test', publisher='local',
                    acquiredAt='2020-01-01T00:00:00+00:00', kind='audio', channel='local', origin='generated',
                    scope=['internal'], allowed=['synthesis', 'voice-cloning'], rightsEvidence='test-only reference',
                    consent=dict(confirmed=True, basis='synthetic-test', scope='internal'), sha256=sha(audio),
                    evidenceLevel='VERIFIED', verdict='PASS')
        return audio, meta

    def test_clone_source_permission_and_profile_name(self):
        audio, meta = self.reference()
        folder = Path('profiles')
        for change in [dict(rightsEvidence='UNKNOWN'), dict(allowed=['synthesis']), dict(verdict='BLOCKED'),
                       dict(scope=[]), dict(consent={}), dict(origin='original'), dict(sha256='0'*64),
                       dict(expires='2020-01-01T12:00:00+00:00'), dict(kind='video')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                profiles.enroll(self.tts, folder, 'Demo', audio, dict(meta, **change), PINS, PRESETS)
        for bad in ('mai anh', '../user', ' '):
            with self.assertRaises(ValueError):
                profiles.enroll(self.tts, folder, bad, audio, meta, PINS, PRESETS)
        self.assertFalse(folder.exists())

    def test_clone_round_trip_redaction_and_tamper(self):
        audio, meta = self.reference()
        folder = Path('profiles')
        digest = profiles.enroll(self.tts, folder, 'Demo', audio, meta, PINS, PRESETS)
        with self.assertRaises(ValueError):
            profiles.enroll(self.tts, folder, 'DEMO', audio, meta, PINS, PRESETS)
        private = profiles.library(folder, PRESETS, PINS, {'Demo'})
        self.assertEqual(private['Demo'][1]['profile'], digest)
        self.lines[0]['voice'] = 'Demo'
        save('lines.json', self.lines)
        with contextlib.redirect_stdout(io.StringIO()):
            voice.record(self.tts, PRESETS, private, PINS)
        self.assertEqual(self.tts.calls[0][2]['voice']['codes'].shape, (10, 16))
        for secret in ('speaker_emb', 'rightsEvidence', 'test-only reference', 'codes'):
            self.assertNotIn(secret, voice.LOG.read_text(encoding='utf8'))
        path, = folder.glob('*.json')
        data = read(path)
        self.assertEqual(data['reference'], meta)
        data['reference']['consent']['confirmed'] = False
        save(path, data)
        with self.assertRaisesRegex(ValueError, 'checksum'):
            profiles.library(folder, PRESETS, PINS)
        self.assertEqual(profiles.library(folder, PRESETS, PINS, set()), {})

    def test_consent_rechecked_at_use(self):
        audio, meta = self.reference()
        folder = Path('profiles')
        profiles.enroll(self.tts, folder, 'Demo', audio, meta, PINS, PRESETS)
        path, = folder.glob('*.json')
        data = read(path)
        data.pop('checksum')
        data['reference']['expires'] = '2020-01-01T12:00:00+00:00'
        data['checksum'] = profiles.fingerprint(data)
        save(path, data)
        with self.assertRaisesRegex(ValueError, 'expired'):
            profiles.library(folder, PRESETS, PINS, {'Demo'})


if __name__ == '__main__':
    unittest.main()
