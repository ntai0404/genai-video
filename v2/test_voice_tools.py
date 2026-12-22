"""Offline dialogue production checks. Real models are exercised in the local listening lab."""
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
import hashlib
import io
import os
import shutil
import subprocess as sp
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile

import audio_preview
from contracts import read, save, sha
from dialogue import RATE, caption_text
import local_voice as voice
import mastering
import sound
from test_local_voice import Engine, PINS, PRESETS
import vocal_cues as cues
import voice_asr as asr
import voice_profiles as profiles


def tone(hz, seconds=.56, gain=.12):
    return gain * np.sin(np.arange(round(RATE * seconds)) * 2 * np.pi * hz / RATE)


class Sandbox(unittest.TestCase):
    def setUp(self):
        base = voice.PROJECT / 'runs/v2'
        base.mkdir(exist_ok=True, parents=True)
        tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.folder = Path.cwd()


class CueTests(Sandbox):
    def test_aliases_and_captions(self):
        for tag, names in cues.TAGS.items():
            for name in names:
                token = name if name.startswith('<') else f'[ {name.upper()} ]'
                row = dict(text=f'Này {token}, Ổn chứ?')
                self.assertEqual(cues.plan(row)['mode'], 'hybrid')
                items = cues.split(row['text'])
                self.assertEqual(items[1][0], tag)
                self.assertEqual(items[-1], ('speech', 'Ổn chứ?'))
                self.assertEqual(caption_text(row), 'Này, Ổn chứ?')
        self.assertIsNone(cues.plan(dict(text='Không có tag.')))

    def test_invalid_tag_options_and_tag_only_refuse(self):
        for row in [dict(text='[cười]'), dict(text='Chờ. <|emotion_77|>'),
                    dict(text='Chờ.', cueMode='native'), dict(text='[cười] Sao?', cueMode='guess'),
                    dict(text='[cười] Sao?', cueBank='other'),
                    dict(text='[cười] Sao?', cueMode='native', cueBank='low')]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                cues.plan(row)

    def test_all_six_sources_decode_and_are_pinned(self):
        sources = read(cues.LOCK)
        self.assertEqual(set(sources), {'high', 'low'})
        for bank in sources.values():
            self.assertEqual(set(bank), set(cues.TAGS))
            for item in bank.values():
                self.assertIn('freesound.org/people/', item['source'])
                self.assertEqual(sha(cues.ROOT / item['path']), item['sha256'])
                x = cues.cue(item)
                self.assertGreater(np.max(np.abs(x)), .01)
                self.assertEqual((x[0], x[-1]), (0, 0))
        for incorrect in [dict(license='UNKNOWN'), dict(bytes=1), dict(sha256='0'*64), dict(path='../test.mp3')]:
            with self.assertRaises(ValueError):
                cues.cue(dict(item, **incorrect))

    def test_auto_register_real_mix_and_crossfade(self):
        for hz, bank in [(119, 'low'), (220, 'high')]:
            with self.subTest(hz=hz):
                text = 'Đấy! [cười] Được chưa?'
                spoken = []
                def speak(words):
                    spoken.append(words)
                    return np.pad(tone(hz), 3600)
                x, info = cues.compose(text, cues.plan({'text': text}), speak)
                self.assertEqual(spoken, ['Đấy!', 'Được chưa?'])
                self.assertEqual(info['bank'], bank)
                segs = info['segments']
                self.assertEqual(segs[1]['source'], read(cues.LOCK)[bank]['laugh'])
                self.assertEqual(segs[-1]['rawEnd'], len(x))
                self.assertTrue(np.isfinite(x).all())
                for a, b in zip(segs, segs[1:]):
                    self.assertEqual(a['rawEnd'] - b['rawStart'], round(.018 * RATE))
                for s in segs:
                    self.assertEqual(s['meter'], 'LUFS')
                    self.assertAlmostEqual(s['measured'] + s['gainDb'], -20 + s['relativeDb'], places=1)

    def test_adjacent_tags_and_early_onset_inside_phrase(self):
        text = '[thở dài] [hắng giọng] Thôi. [cười]'
        x, info = cues.compose(text, cues.plan({'text': text, 'cueBank': 'low'}),
                               lambda s: np.pad(tone(177), (480, 2800)))
        self.assertEqual([i['kind'] for i in info['segments']], ['sigh', 'throat', 'speech', 'laugh'])
        self.assertEqual(info['speechFlags'], ['EARLY_ONSET'])
        self.assertTrue(np.isfinite(x).all())
        self.assertEqual((x[0], x[-1]), (0., 0.))

    def test_native_control_and_bad_lock(self):
        tts = Engine()
        text = 'Được [cười] rồi.'
        plan = cues.plan(dict(text=text, cueMode='native'))
        take = voice.synthesize(tts, text, 'Mai Anh', voice.DEFAULTS, {}, Path('t.wav'), plan)
        self.assertNotIn('composition', take)
        self.assertEqual(tts.calls[0][0], text)
        with self.assertRaisesRegex(ValueError, 'cue source lock'):
            voice.synthesize(tts, text, 'Mai Anh', voice.DEFAULTS, {}, Path('x.wav'),
                             dict(mode='hybrid', bank='low', lock='changed'))
        self.assertFalse(Path('x.wav').exists())
        self.assertEqual(tts.engine.babble_retries, 9)


class ReferenceTests(Sandbox):
    def test_stereo_dc_silence_and_gain(self):
        # Two equal channels plus a DC bias, with just over six seconds of real signal.
        x = np.pad(tone(220, 6, .035), RATE//2)
        z = np.column_stack([x+.001, x+.002])
        y, meta = profiles.prepare_reference(z, RATE)
        self.assertEqual(meta['channels'], 2)
        self.assertEqual(meta['removedHead'], round(.38 * RATE))
        self.assertEqual(meta['removedTail'], round(.38 * RATE))
        self.assertAlmostEqual(float(np.mean(y)), 0., places=5)
        self.assertAlmostEqual(float(np.sqrt(np.mean(y*y))), .1, delta=.004)
        self.assertLessEqual(max(abs(y)), .851)
        self.assertNotIn('SHORT_REFERENCE', meta['warnings'])

    def test_short_hot_and_continuous_alerts(self):
        y, meta = profiles.prepare_reference(tone(200, 2, 1.)[:, None], RATE)
        self.assertLessEqual(meta['peak'], .85)
        self.assertEqual(set(meta['warnings']),
                         {'POSSIBLE_CLIPPING', 'SHORT_REFERENCE', 'CHECK_NOISE_OR_CONTINUOUS_SPEECH'})
        _, meta = profiles.prepare_reference(tone(200, 8, .002)[:, None], RATE)
        self.assertEqual(meta['gainDb'], 20.)

    def test_bad_reference_never_truncated_or_guessed(self):
        x = tone(120)
        for z in [x, np.ones((20, 1)), np.column_stack((x, -x)), np.ones((8 * RATE + 1, 1)),
                  np.array([[np.inf]]), np.full((120, 3), .01), np.empty((0, 1))]:
            with self.assertRaises(ValueError):
                profiles.prepare_reference(z, RATE)

    def test_authorized_copy_conditioned_in_private_folder_only(self):
        x = np.pad(tone(130, 5), RATE//2)
        audio, folder = Path('source.wav'), Path('profiles')
        wavfile.write(audio, RATE, np.rint(x * 32767).astype(np.int16))
        meta = dict(source='test signal', entity='unit test', publisher='local test', edition='fixture',
                    acquiredAt='2020-01-01T00:00:00+00:00', kind='audio', channel='user', origin='original',
                    scope=['internal'], allowed=['synthesis', 'voice-cloning'], rightsEvidence='test harness only',
                    consent=dict(confirmed=True, basis='speaker-permission', scope='internal'), sha256=sha(audio),
                    evidenceLevel='VERIFIED', verdict='PASS')
        sf = SimpleNamespace(info=lambda p: SimpleNamespace(duration=6., channels=1),
                             read=lambda p, **kwargs: (x[:, None], RATE),
                             write=lambda p, y, rate, **kw: wavfile.write(p, rate, np.rint(y * 32767).astype(np.int16)))
        tts = Engine()
        def encode(p, denoise):
            self.assertFalse(denoise)
            self.assertTrue(Path(p).is_relative_to(folder.resolve()))
            self.assertEqual(len(wavfile.read(p)[1]), round(5.24 * RATE))
            return np.ones(192), np.ones((10, 16), dtype=int)
        tts.encode_reference = encode
        with patch.dict(sys.modules, {'soundfile': sf}):
            with self.assertRaisesRegex(ValueError, 'consent'):
                profiles.enroll(tts, folder, 'Test', audio, dict(meta, consent={}), PINS, PRESETS, denoise=False)
            profiles.enroll(tts, folder, 'Test', audio, meta, PINS, PRESETS, denoise=False)
        self.assertEqual(sha(audio), meta['sha256'])
        profile, = folder.iterdir()
        self.assertNotEqual(read(profile)['conditioning']['sha256'], sha(audio))
        self.assertFalse(read(profile)['denoise'])
        receipt = profiles.library(folder, PRESETS, PINS)['Test'][1]
        self.assertEqual(receipt['reference'], meta['sha256'])
        self.assertNotIn('speaker_emb', receipt)
        self.assertNotIn('conditioning', receipt)


class ASRTests(Sandbox):
    def test_tags_punctuation_numbers_and_spacing(self):
        result = asr.compare('Đúng [thở dài] 6h15, mua 21 vé.','đúng sáu giờ mười lăm mua hai mươi mốt vé!')
        self.assertEqual((result['similarity'], result['flags'], result['suggestRetry']), (1, [], False))
        self.assertNotIn('[', result['expected'])

    def test_omitted_repeated_substituted_and_blank_words(self):
        script = 'Buổi sáng Lan mang ba cuốn sách đến trường.'
        for heard, flag in [('Lan mang ba cuốn sách đến trường.', 'ASR_FIRST_WORD'),
                            ('Uổi sáng Lan mang ba cuốn sách đến trường.', 'ASR_ONSET'),
                            ('Buổi sáng Lan mang sách đến trường.', 'ASR_MISSING'),
                            ('Buổi sáng Lan mang ba cuốn sách đến trường đến trường.', 'ASR_EXTRA'),
                            ('Buổi sáng Lan về quê thăm ông bà.', 'ASR_MISMATCH'),
                            ('', 'ASR_MISSING')]:
            with self.subTest(heard=heard):
                report = asr.compare(script, heard)
                self.assertIn(flag, report['flags'])
                self.assertTrue(report['suggestRetry'])
                self.assertTrue(report['changes'])
                self.assertEqual(heard, report['transcript'])

    def test_different_tone_reviewed_without_automatic_retakes(self):
        discrepancy = asr.compare('Cà phê sữa nhé.', 'Cà phê nữa nhé.')
        self.assertIn('ASR_WORD_CHANGE', discrepancy['flags'])
        report = asr.suggestions([dict(id='a', flags=discrepancy['flags'], checks=dict(asr=discrepancy)),
                                  dict(id='b', flags=['EARLY_ONSET']), dict(id='c', flags=[]),
                                  dict(id='d', flags=['ASR_MISSING'], checks={'asr': {'suggestRetry': True}})])
        self.assertEqual(report, dict(flaggedIds=['a','b','d'], retryCandidates=['b','d'], listeningRequired=True))

    def test_raw_attack_survives_padding_even_when_asr_matches(self):
        for leading, reason in [(0, 'HOT_START'), (480, 'EARLY_ONSET'), (1600, None)]:
            x = np.pad(tone(200), (leading, 2000))
            info, flags = mastering.check_take('Mây ơi.', x, np.pad(x, 2600))
            self.assertIn('first20msDbfs', info)
            self.assertEqual(flags, [reason] if reason else [])

    def test_cache_offline_missing_or_tampered_fails_closed(self):
        cache = self.folder / 'cache'
        lock = self.folder / 'pin.json'
        spec = read(asr.LOCK)
        self.assertEqual(set(spec['files']), set(asr.FILES))
        self.assertEqual(spec['version'], '2.0.4')
        base = cache / spec['revision']
        base.mkdir(parents=True)
        for name, entry in spec['files'].items():
            self.assertRegex(entry['sha256'], '^[a-f0-9]{64}$')
            (base / name).write_bytes(b'pin')
            entry.update(bytes=3, sha256=sha(base / name))
        save(lock, spec)
        with patch.multiple(asr, CACHE=cache, LOCK=lock), patch.object(asr.sp, 'run') as network:
            self.assertEqual(asr.verify(), base)
            (base / asr.FILES[0]).write_bytes(b'BAD')
            with self.assertRaisesRegex(ValueError, 'bad ASR weights'):
                asr.verify()
            (base / asr.FILES[0]).unlink()
            with self.assertRaisesRegex(ValueError, 'missing'):
                asr.verify()
            network.assert_not_called()

    def test_reject_wrong_download_without_publishing(self):
        def download(args, **kw):
            Path(args[-1]).write_bytes(b'wrong')
        with patch.object(asr, 'CACHE', self.folder), patch.object(asr.sp, 'run', side_effect=download):
            with self.assertRaisesRegex(ValueError, 'bad ASR weights'):
                asr.verify(fetch=True)
        self.assertFalse(list(self.folder.rglob('*.onnx')))

    def test_second_model_archive_pins_and_explicit_fetch_only(self):
        lock = self.folder / 'pin.json'
        spec = read(asr.PHO_LOCK)
        self.assertEqual(set(spec['files']), set(asr.PHO_FILES))
        bundle = self.folder / 'input.tar.gz'
        with tarfile.open(bundle, 'w:gz') as t:
            for name in (*asr.PHO_FILES, '../unlisted.bin'):
                item = tarfile.TarInfo(name)
                item.size = 3
                t.addfile(item, io.BytesIO(b'abc'))
                if name in spec['files']:
                    spec['files'][name] = dict(bytes=3, sha256=hashlib.sha256(b'abc').hexdigest())
        spec['archive'].update(bytes=bundle.stat().st_size, sha256=sha(bundle))
        save(lock, spec)
        with patch.multiple(asr, PHO_LOCK=lock, CACHE=self.folder), patch.object(
                asr.sp, 'run', side_effect=lambda args, **kw: shutil.copyfile(bundle, args[-1])) as net:
            with self.assertRaisesRegex(ValueError, 'missing PhoWhisper'):
                asr.verify_pho()
            net.assert_not_called()
            base = asr.verify_pho(fetch=True)
            self.assertEqual(asr.verify_pho(), base)
            net.assert_called_once()
            self.assertEqual({p.name for p in base.iterdir()}, set(asr.PHO_FILES))
            (base / asr.PHO_FILES[-1]).write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError, 'bad ASR weights'):
                asr.verify_pho()

    def test_corroboration_is_advisory_and_keeps_primary_flags(self):
        model = asr.VietASR.__new__(asr.VietASR)
        model.info = dict(mode=asr.WITH_PHO)
        model.pho = Path('pho')
        stream = SimpleNamespace(accept_waveform=lambda *_: None, result=SimpleNamespace(text='Hôm nay'))
        model.engine = SimpleNamespace(create_stream=lambda: stream, decode_stream=lambda _: None)
        script = 'Hôm nay đi thôi.'
        wavfile.write('a.wav', RATE, (tone(160)*32767).astype('int16'))
        with patch.object(model, '_second_opinion', return_value=asr.compare(script, script)) as second:
            report = model.check('a.wav', script)
            self.assertIn('ASR_DISAGREE', report['flags'])
            self.assertIn('ASR_MISSING', report['flags'])
            self.assertTrue(report['primarySuggestRetry'])
            self.assertFalse(report['suggestRetry'])
            self.assertEqual(report['wavSha256'], sha('a.wav'))
            self.assertEqual(report['transcript'], 'Hôm nay')
            stream.result.text = script
            model.check('a.wav', script)
            second.assert_called_once()
            stream.result.text = 'Hôm nay'
            wavfile.write('long.wav', RATE, (tone(160, 21)*32767).astype('int16'))
            result = model.check('long.wav', script)
            self.assertTrue(result['suggestRetry'])
            self.assertIn('ASR_VERIFY_TOO_LONG', result['flags'])
            second.assert_called_once()

    def test_asr_cli_fetch_does_not_load_tts_or_download_extras(self):
        with patch.object(sys, 'argv', ['voice', '--fetch-asr']), patch.object(voice, 'load_tts') as sdk, \
             patch.object(asr, 'verify') as fetch, patch.object(asr, 'verify_pho') as extra, \
             redirect_stdout(io.StringIO()):
            voice.main()
            fetch.assert_called_once_with(fetch=True)
            extra.assert_not_called()
            sdk.assert_not_called()

    def test_reject_invalid_options_before_loading(self):
        for args in [('--fetch-asr','--retry','a'), ('--no-denoise',), ('--asr-model','missing.bin'),
                     ('--suggest-retry','--list')]:
            with patch.object(sys, 'argv', ['voice', *args]), self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                voice.main()


class ProductionTests(Sandbox):
    def test_joint_pipeline_retry_inherits_asr_and_never_approves(self):
        class Offline:
            modes = []

            def __init__(self, mode):
                self.modes.append(mode)
                self.init_ms = 45

            def check(self, path, text):
                return dict(asr.compare(text, 'Chờ.'), mode=self.modes[-1], wavSha256=sha(path),
                            engine='sherpa-onnx CPU')
        tts = Engine()
        lines = [dict(id='a', voice='Mai Anh', text='Chờ. [thở dài] Lâu thật!'),
                 dict(id='b', voice='Quốc Tuấn', text='Chờ.')]
        save('lines.json', lines)
        phones = lambda text, mapping: dict(phonemes=[text], dictionaryChanged=False)
        with patch.object(asr, 'VietASR', Offline), patch.object(voice, 'pronunciations', phones), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            voice.record(tts, PRESETS, {}, PINS, asr=Path(asr.WITH_PHO))
            previous = read('voice.json')
            self.assertEqual(previous['preflight']['transcribedIds'], ['a', 'b'])
            self.assertIn('a', previous['preflight']['retryCandidates'])
            self.assertTrue(previous['preflight']['listeningRequired'])
            self.assertFalse(Path('listening.json').exists())
            self.assertEqual([x[0] for x in tts.calls], ['Chờ.', 'Lâu thật!', 'Chờ.'])
            self.assertEqual(previous['takes'][0]['phonemes'], ['Chờ.', 'Lâu thật!'])
            self.assertEqual(previous['takes'][0]['checks']['asr']['wavSha256'], sha('a.wav'))
            voice.record(tts, PRESETS, {}, PINS, retry=['b'])
            self.assertEqual(Offline.modes, [asr.WITH_PHO, asr.WITH_PHO])
            self.assertEqual(sound.recording(lines)['takes'][0], previous['takes'][0])
            orig = sha('voice.json')
            lines[0]['cueBank'] = 'high'
            save('lines.json', lines)
            with self.assertRaisesRegex(ValueError, 'changed input, retry a'):
                voice.record(tts, PRESETS, {}, PINS, retry=['b'])
            self.assertEqual(sha('voice.json'), orig)

    def test_speech_only_mix_and_cc0_sources(self):
        lines = [dict(id='laugh', voice='Mai Anh', text='Ừ. [cười] Đi nhé.')]
        save('lines.json', lines)
        Path('score.py').touch()
        Path('scene.py').touch()
        with patch.object(voice, 'pronunciations', return_value=dict(phonemes=['a'], dictionaryChanged=False)), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            voice.record(Engine(), PRESETS, {}, PINS)
        save('listening.json', dict(voiceLog=sha('voice.json'), takes={
            'laugh': dict(evidenceLevel='VERIFIED', verdict='PASS', finding='fixture, speech before and after cue',
                          sha256=sha('laugh.wav'))}))
        plan = dict(seconds='4', fps='24')
        sound.score(plan, creator='test', captions='sidecar', authored={
            'lines.json': 'text', 'scene.py': 'support', 'score.py': 'support', 'listening.json': 'support'})
        sources = read('settings.json')['rights']
        self.assertEqual(sources['laugh.wav']['parentHash'], sha('laugh.raw.wav'))
        self.assertEqual(sources['laugh.wav']['cueSources'][0]['license'], 'CC0-1.0')
        self.assertIn('Ừ. Đi nhé.', Path('vi.srt').read_text('utf8'))
        self.assertNotIn('[cười]', Path('vi.srt').read_text('utf8'))


class EditorPreviewTests(Sandbox):
    def make_master(self, channels=1, silent=False):
        source = self.folder / f'job-{channels}'
        source.mkdir()
        path = source / 'master.mp4'
        x = tone(293, 1)
        if channels == 2:
            x = np.column_stack((x, tone(521, 1)))
        wavfile.write('in.wav', RATE, np.rint(x * (0 if silent else 32767)).astype(np.int16))
        sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i', 'color=s=96x64:r=24:d=1',
                '-i', 'in.wav', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', path], check=True)
        return path

    def test_editor_copy_mono_stereo_sync_idempotence_and_boundaries(self):
        for count in (1, 2):
            src = self.make_master(count)
            before = sha(src)
            dest = self.folder / f'preview-{count}.mp4'
            record = audio_preview.preview(src, dest)
            self.assertEqual(sha(src), before)
            self.assertEqual(record['master'], before)
            self.assertEqual(record['lagSamples'], 0)
            self.assertEqual(audio_preview.preview(src, dest), record)
            self.assertEqual([x['codec_name'] for x in audio_preview.streams(dest)], ['h264', 'mp3'])
            for unsafe in (src, self.folder / 'master.mp4', src.with_name('test.mp4'),
                           voice.PROJECT / 'v2' / 'outside.mp4'):
                with self.assertRaisesRegex(ValueError, 'outside the job'):
                    audio_preview.preview(src, unsafe)
        Path('manifest.json').touch()
        with self.assertRaisesRegex(ValueError, 'outside the job'):
            audio_preview.preview(src, self.folder / 'packed.mp4')

    def test_silent_source_refused(self):
        src = self.make_master(silent=True)
        with self.assertRaisesRegex(ValueError, 'silent master'):
            audio_preview.preview(src, self.folder / 'out.mp4')
        self.assertFalse(Path('out.mp4').exists())


if __name__ == '__main__':
    unittest.main()
