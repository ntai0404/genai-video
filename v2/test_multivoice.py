"""Offline production contracts. External neural runtimes and the Kaggle CLI are replaced at their boundaries."""
import ast
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from scipy.io import wavfile

from contracts import read, save, sha
from dialogue import caption_text, RATE
import local_voice as voice
import sound
from test_local_voice import Engine, PINS, PRESETS
from test_voice_tools import Sandbox, tone
import vocal_cues as cues
import voice_engines as engines
import voice_kaggle as remote


class PrecisionTests(Sandbox):
    def cache(self):
        self.enterContext(patch.multiple(voice, HUB=Path('hub'), LOCK=Path('lock.json')))
        rows = []
        for name in ('onnx_update/fp', 'onnx_int8/config', 'onnx_int8/model'):
            path = voice.model_path('org/v3', 'pin', name)
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(name.encode())
            rows.append(['org/v3', 'pin', name, len(name), sha(path)])
        ref = voice.HUB / 'models--org--v3/refs/main'
        ref.parent.mkdir()
        ref.write_text('pin')
        save(voice.LOCK, rows)
        return path

    def test_int8_lock_coverage(self):
        rows = read(voice.LOCK)
        quant = {name.split('/')[1]: (rev, size, digest) for _, rev, name, size, digest in rows
                 if name.startswith('onnx_int8/')}
        fp = {name.split('/')[1] for _, _, name, *_ in rows if name.startswith('onnx_update/')}
        self.assertEqual(len(quant), 7)
        self.assertEqual(set(quant), fp)
        for rev, size, digest in quant.values():
            self.assertEqual(rev, 'b5daee790bf7f94da74232259b4d8388dd2b80a7')
            self.assertGreater(size, 0)
            self.assertRegex(digest, '^[a-f0-9]{64}$')

    def test_automatic_default_and_partial_cache(self):
        last = self.cache()
        self.assertEqual(voice.choose_precision(), 'int8')
        self.assertEqual(voice.verify_models(), {'org/v3': 'pin'})
        self.assertEqual(voice.choose_precision('fp32'), 'fp32')
        last.unlink()
        with patch.object(engines, 'download') as call:
            self.assertEqual(voice.choose_precision(), 'fp32')
            self.assertEqual(voice.verify_models(), {'org/v3': 'pin'})
            with self.assertRaisesRegex(ValueError, 'missing'):
                voice.verify_models(precision='int8')
            call.assert_not_called()

    def test_fetch_only_missing_and_do_not_replace_corruption(self):
        last = self.cache()
        last.unlink()
        with patch.object(engines, 'download', side_effect=lambda url, path, info: path.write_bytes(b'onnx_int8/model')) as fetch:
            voice.verify_models(fetch=True)
            self.assertEqual(fetch.call_count, 1)
            self.assertIn('/resolve/pin/onnx_int8/model', fetch.call_args.args[0])
            last.write_bytes(b'onnx_int8/broken')
            for options in [{}, {'fetch': True}, {'precision': 'int8'}]:
                with self.assertRaisesRegex(ValueError, 'corrupt'):
                    voice.verify_models(**options)
            self.assertTrue(voice.verify_models(precision='fp32'))
            self.assertEqual(fetch.call_count, 1)

    def test_download_cannot_publish_bad_content(self):
        def wrong(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(b'wrong')
        with patch.object(engines.sp, 'run', side_effect=wrong):
            with self.assertRaises(ValueError):
                engines.download('https://example.invalid', Path('result'), dict(bytes=5, sha256='0' * 64))
        self.assertFalse(Path('result').exists())


class MultiVoiceTests(Sandbox):
    def test_kokoro_fp32_locked_locales(self):
        spec = engines.manifest('kokoro')
        self.assertEqual(spec['precision'], 'fp32')
        self.assertEqual(spec['revision'], '1939ad2a8e416c0acfeecc08a694d14ef25f2231')
        self.assertEqual(spec['files']['onnx/model.onnx']['bytes'], 325532232)
        for name, locale in spec['voices'].items():
            self.assertIn('voices/' + name + '.bin', spec['files'])
            params, rec = engines.describe(dict(engine='kokoro', voice=name))
            self.assertEqual((params['locale'], rec['nativeRate']), (locale, 24000))
        for changes in [dict(language='vi'), dict(instruct='quiet'), dict(kaggle=True), dict(voice='../other')]:
            with self.assertRaises(ValueError):
                engines.describe(dict(engine='kokoro', voice='af_heart') | changes)

    def test_kokoro_download_and_offline_integrity(self):
        fake = Path('source')
        fake.write_bytes(b'abc')
        spec = dict(repo='fixture/tts', revision='pin', files={'weights': dict(bytes=3, sha256=sha(fake))})
        with patch.object(engines, 'ROOT', Path('models')), patch.object(engines, 'manifest', return_value=spec), \
             patch.object(engines, 'download', side_effect=lambda u, p, e: (p.parent.mkdir(parents=True), p.write_bytes(b'abc'))) as fetch:
            with self.assertRaisesRegex(ValueError, '--fetch kokoro'):
                engines.verify('kokoro')
            base = engines.verify('kokoro', fetch=True)
            self.assertEqual(engines.verify('kokoro'), base)
            (base / 'weights').write_bytes(b'bad')
            with self.assertRaises(ValueError):
                engines.verify('kokoro')
            self.assertEqual(fetch.call_count, 1)

    def test_24k_resampling_and_invalid_output(self):
        x = tone(440, seconds=1)[::2]
        y = engines.mono48(x, 24000)
        self.assertEqual(len(y), RATE)
        self.assertEqual(int(np.abs(np.fft.rfft(y)).argmax()), 440)
        for a, rate in [(x, 22050), (x.reshape(-1, 2), RATE), (np.array([np.nan]), RATE),
                        (np.zeros(10, np.int32), RATE)]:
            with self.assertRaises(ValueError):
                engines.mono48(a, rate)

    def test_one_session_multilingual_log_and_selective_retry(self):
        rows = [dict(id='intro', voice='Mai Anh', text='Xin chào.'),
                dict(id='order', engine='kokoro', language='en', voice='af_heart', text='Coffee, please.'),
                dict(id='fin', engine='kokoro', language='es', voice='ef_dora', text='Gracias.')]
        save('lines.json', rows)
        speak = Mock(return_value=engines.mono48(tone(212)[::2], 24000))
        tts = Engine()
        with patch.object(engines, 'verify'), patch.object(engines, 'kokoro', return_value=speak) as init, \
             patch.object(voice, 'spoken_phones', return_value=dict(phonemes=['a'])), patch.object(remote, 'run') as cloud:
            voice.record(tts, PRESETS, {}, PINS, precision='int8')
            log = sound.recording(rows)
            self.assertEqual((init.call_count, speak.call_count), (1, 2))
            self.assertEqual([c.args[2]['locale'] for c in speak.call_args_list], ['en-us', 'es'])
            self.assertTrue(log['offline'])
            self.assertEqual(log['precision'], 'mixed')
            self.assertEqual([t['precision'] for t in log['takes']], ['int8', 'fp32', 'fp32'])
            for take in log['takes']:
                rate, pcm = wavfile.read(take['path'])
                self.assertEqual((rate, pcm.dtype, pcm.ndim), (RATE, np.int16, 1))
                self.assertLessEqual(take['after']['truePeakDbtp'], -2)
                self.assertEqual(take['raw']['sha256'], sha(take['raw']['path']))
            voice.record(tts, PRESETS, {}, PINS, retry=['fin'])
            self.assertEqual(sound.recording(rows)['takes'][:2], log['takes'][:2])
            self.assertEqual((len(tts.calls), speak.call_count), (1, 3))
            cloud.assert_not_called()
            rows[1].update(engine='qwen3', voice='Ryan', instruct='Ask quietly')
            save('lines.json', rows)
            with self.assertRaisesRegex(ValueError, 'changed engine'):
                voice.record(tts, PRESETS, {}, PINS, retry=['fin'])

    def test_retry_switches_first_and_last_vieneu_without_touching_other_engines(self):
        en = dict(id='line', engine='kokoro', voice='af_heart', text='Hi there.')
        vi = dict(id='line', voice='Mai Anh', text='Xin chào.')
        other = dict(en, id='second', text='Good morning.')
        with patch.object(engines, 'verify'), patch.object(engines, 'kokoro', return_value=lambda *_: tone(220)), \
             patch.object(voice, 'spoken_phones', return_value=dict(phonemes=['a'])):
            save('lines.json', [en, other])
            voice.record(None, set(), {}, {})
            original = sound.recording([en, other])['takes'][1]
            for row, pins in [(vi, PINS), (en, {})]:
                save('lines.json', [row, other])
                voice.record(Engine(), PRESETS, {}, pins, retry=['line'])
                log = sound.recording([row, other])
                self.assertEqual(log['model'], pins)
                self.assertEqual(log['takes'][1], original)
                self.assertEqual(log['takes'][0]['engine'], row.get('engine', 'vieneu'))
                if row == vi:
                    with self.assertRaisesRegex(ValueError, 'different voice engine'):
                        voice.record(Engine(), PRESETS, {}, {}, retry=['second'])

    def test_kokoro_only_does_not_open_vieneu_or_asr(self):
        line = dict(id='order', engine='kokoro', voice='af_heart', text='Coffee, please.')
        save('lines.json', [line])
        with patch.object(sys, 'argv', ['local_voice.py']), patch.object(voice, 'verify_models') as pins, \
             patch.object(voice, 'load_tts') as sdk, patch.object(engines, 'verify'), \
             patch.object(engines, 'kokoro', return_value=lambda *_: tone(220)):
            voice.main()
            pins.assert_not_called()
            sdk.assert_not_called()
        log = sound.recording([line])
        self.assertEqual(log['preflight']['transcribedIds'], [])
        self.assertEqual(log['takes'][0]['engine'], 'kokoro')
        log['takes'][0]['engine'] = 'vieneu'
        save('voice.json', log)
        with self.assertRaisesRegex(ValueError, 'stale voice'):
            sound.recording([line])


class ReactionTests(Sandbox):
    def test_vietnamese_and_english_tags_cannot_leak_into_srt(self):
        actions = ['cười nhẹ', 'cười phá', 'cười khẩy', 'thở dài', 'hắng giọng', 'giật mình',
                   'nức nở', 'ngáp', 'ho', 'ngập ngừng', 'trầm trồ', 'hụt hơi']
        rows = []
        for i, (key, action) in enumerate(zip(cues.TAGS, actions)):
            text = f'Chào [{action.upper()}] [{key}], bạn.'
            row = dict(id='r' + str(i), text=text)
            self.assertEqual(caption_text(row), 'Chào, bạn.')
            with self.assertRaises(ValueError):
                caption_text(dict(row, caption=text))
            self.assertEqual([k for k, _ in cues.split(text)], ['speech', key, key, 'speech'])
            rows.append(row)
            wavfile.write(row['id'] + '.wav', RATE, (tone(200) * 32768).astype(np.int16))
        self.assertEqual(len(rows), 12)
        plan = dict(seconds='12', fps='30')
        sound.mix(plan, rows, captions='sidecar')
        srt = Path('vi.srt').read_text('utf8')
        self.assertNotRegex(srt.replace(' --> ', ''), r'[\[\]<>]')
        self.assertEqual(srt.count('Chào, bạn.'), 12)
        self.assertTrue(all(c['caption'] == 'Chào, bạn.' for c in plan['cues']))

    def test_both_banks_resample_and_preserve_hashes(self):
        sources = read(cues.LOCK)
        hashes = set()
        for bank in ('low', 'high'):
            for k, source in sources[bank].items():
                x = cues.cue(source)
                rate, raw = wavfile.read(cues.ROOT / source['path'])
                self.assertEqual(rate, source['rate'])
                self.assertEqual(len(x) - cues.FADE * 2, (len(raw) * RATE + rate - 1) // rate)
                self.assertIn('publicdomain/zero/1.0/', source['licenseUrl'])
                self.assertRegex(source['originalSha256'], '^[0-9a-f]{64}$')
                hashes.add(source['sha256'])
        self.assertEqual(len(hashes), 24)

    def test_praat_ratio_fallback_and_rubberband(self):
        fake = SimpleNamespace(Sound=Mock(), praat=Mock(), PraatError=RuntimeError)
        fake.praat.call.return_value.values = [tone(220)[::2]]
        x = np.pad(tone(170), cues.FADE)
        with patch.dict(sys.modules, {'parselmouth': fake}), \
             patch.object(cues, '_f0', side_effect=[(100., .8), (240., .7), (0., .1), (105., .6),
                                                      (350., .6), (120., .7)]), \
             patch.object(cues, '_rubber', side_effect=lambda v, *_: v) as rb:
            y, match = cues.match_pitch(x, tone(230), 'praat')
            self.assertEqual(len(y), len(x))
            self.assertEqual(match['pitchFactor'], 1.17)
            self.assertGreater(match['formantFactor'], 1)
            self.assertEqual(fake.praat.call.call_args.args[1], 'Change gender')
            fallback = cues.match_pitch(x, tone(105), 'praat')[1]
            self.assertEqual((fallback['fallback'], fallback['pitchFactor']), ('low voicing', 1.055))
            rubber = cues.match_pitch(x, tone(120), 'rubber')[1]
            self.assertEqual((rubber['pitchFactor'], rubber['formantFactor']), (.85, 1.))
            self.assertEqual([x.args[2] for x in rb.call_args_list], ['shifted', 'preserved'])

    def test_match_is_opt_in_and_not_native(self):
        self.assertNotIn('match', cues.plan(dict(text='[cười nhẹ] Hi.')))
        for row in [dict(text='Hi.', cueMatch='rubber'), dict(text='[sigh] Hi.', cueMatch='bad'),
                    dict(text='[wow] Hi.', cueMode='native'),
                    dict(text='[sigh] Hi.', cueMode='native', engine='kokoro')]:
            with self.assertRaises(ValueError):
                cues.plan(row)


class ActorTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.q = dict(id='privatename', text='Wait!', engine='qwen3', voice='Ryan', instruct='Alarmed.', language='en')
        self.v = dict(id='shout', text='Dừng lại!', engine='voxcpm2', voice='design', language='vi', instruct='Gấp gáp')

    def test_gguf_commands_and_master_contract(self):
        rows = [self.q, dict(self.v, voice='vi-neutral')]
        save('lines.json', rows)
        def simulate(cmd, folder, payload):
            if 'audiocpp' in cmd[0].name:
                self.assertEqual(cmd[cmd.index('--backend')+1], 'cpu')
                request = read(cmd[-1])[0]
                self.assertEqual(request['options'], dict(voice_id='Ryan', instruct='Alarmed.'))
                self.assertEqual(request['text'], 'Wait!')
                self.assertEqual(request['language'], 'English')
                rate = 24000
            else:
                self.assertIn('-r', cmd)
                self.assertEqual(payload, '(Gấp gáp)Dừng lại!\n'.encode('utf8'))
                self.assertEqual(cmd[cmd.index('--n-gpu-layers')+1], '0')
                rate = RATE
            wavfile.write(folder / 'speech.wav', rate, (tone(210)[::RATE // rate] * 32000).astype(np.int16))
            return 'custom component backend=Vulkan0 ' + payload.decode()
        with patch.object(engines, 'ROOT', self.folder), patch.object(engines, 'verify', return_value=self.folder), \
             patch.object(engines, '_run', side_effect=simulate), patch.object(remote, 'run') as cloud:
            voice.record(None, set(), {}, {})
            cloud.assert_not_called()
        log = sound.recording(rows)
        self.assertEqual([t['precision'] for t in log['takes']], ['q8_0', 'q8_0+f16'])
        self.assertEqual(log['takes'][1]['source']['anchor']['origin'], 'generated')
        for t in log['takes']:
            self.assertEqual(wavfile.read(t['path'])[0], RATE)
            self.assertLessEqual(t['after']['truePeakDbtp'], -2)
        rows[1]['instruct'] = 'Khác'
        save('lines.json', rows)
        with self.assertRaisesRegex(ValueError, 'changed input'):
            voice.record(None, set(), {}, {}, retry=['privatename'])

    def test_wrong_or_missing_instructions_and_private_reference(self):
        for row in [dict(self.q, instruct=''), dict(self.q, language='vi'), dict(self.v, voice='../private'),
                    dict(self.v, text='line\nignored'), dict(self.v, voice='vi-neutral', kaggle=True),
                    dict(self.q, kaggle='true'), dict(self.v, instruct='a)hidden')]:
            with self.assertRaises(ValueError):
                engines.describe(row)
        for bad in [dict(self.q, speed=.99), dict(self.q, phoneme_dict={'english': 'word'}),
                    dict(self.q, style='loud'), dict(self.v, engine='other')]:
            with self.assertRaises(ValueError):
                voice.validate([bad], set())

    def test_cli_defers_onnx_until_local_actors_exit_and_preserves_script_order(self):
        rows = [dict(id='intro', voice='Mai Anh', text='Xin chào.'),
                dict(id='en', engine='kokoro', voice='af_heart', text='Hi.'), self.q, self.v]
        save('lines.json', rows)
        save('presets.json', dict(presets={'Mai Anh': {}}))
        order = []
        tts = Engine()
        tts.close = Mock()
        def actor(engine, *_):
            order.append(engine)
            return tone(201)
        def sdk(bits):
            order.append('vieneu-' + bits)
            return tts
        def kokoro(base):
            order.append('kokoro')
            return lambda *_: tone(220)
        with patch.object(sys, 'argv', ['local_voice.py', '--precision', 'int8']), \
             patch.object(voice, 'offline_vieneu', return_value=Path('presets.json')), \
             patch.object(voice, 'verify_models', return_value=PINS), patch.object(voice, 'library', return_value={}), \
             patch.object(voice, 'load_tts', side_effect=sdk), patch.object(engines, 'verify'), \
             patch.object(engines, 'acting', side_effect=actor), patch.object(engines, 'kokoro', side_effect=kokoro), \
             patch.object(voice, 'spoken_phones', return_value=dict(phonemes=['a'])):
            voice.main()
        self.assertEqual(order, ['qwen3', 'voxcpm2', 'vieneu-int8', 'kokoro'])
        tts.close.assert_called_once()
        self.assertEqual([t['id'] for t in sound.recording(rows)['takes']], [r['id'] for r in rows])

    def test_abbreviations_do_not_opt_in_to_remote_acting(self):
        save('lines.json', [dict(self.q, kaggle=True)])
        with patch.object(sys, 'argv', ['local_voice.py', '--kag']), patch.object(sys, 'stderr'), \
             patch.object(remote, 'run') as contact:
            with self.assertRaises(SystemExit) as error:
                voice.main()
            self.assertEqual(error.exception.code, 2)
            contact.assert_not_called()

    def test_neither_opt_in_alone_can_send_a_line(self):
        with patch.object(remote, 'run') as contact, patch.object(engines, 'verify') as load:
            for row, flag in [(self.q, True), (dict(self.v, kaggle=True), False),
                              (dict(self.q, kaggle=True, text='[wow] Wait!'), True),
                              (dict(self.v, engine='vieneu', voice='Mai Anh', kaggle=True), True)]:
                save('lines.json', [row])
                with self.assertRaises(ValueError):
                    voice.record(None, PRESETS, {}, {}, kaggle=flag)
            contact.assert_not_called()
            load.assert_not_called()
        self.assertFalse(Path('voice.json').exists())

    def test_missing_and_expired_credentials_fail_before_push(self):
        row = dict(self.q, kaggle=True)
        save('lines.json', [row])
        with patch.dict(os.environ, {'KAGGLE_CONFIG_DIR': str(self.folder)}, clear=True), \
             patch.object(remote.sp, 'run') as cli:
            with self.assertRaisesRegex(ValueError, 'credentials'):
                voice.record(None, set(), {}, {}, kaggle=True)
            cli.assert_not_called()
        response = SimpleNamespace(returncode=1, stdout=b'', stderr=b'401 unauthorized secret')
        with patch.object(remote, 'account', return_value='owner'), patch.object(remote.shutil, 'which', return_value='cli'), \
             patch.object(remote.sp, 'run', return_value=response) as cli, patch.object(engines, 'acting') as local:
            with self.assertRaisesRegex(ValueError, 'expired') as err:
                voice.record(None, set(), {}, {}, kaggle=True)
            self.assertNotIn('secret', str(err.exception))
            self.assertEqual(cli.call_count, 1)
            self.assertEqual(cli.call_args.args[0][2], 'list')
            local.assert_not_called()
        self.assertFalse(Path('voice.json').exists())

    def test_only_permitted_fields_sent_to_private_worker(self):
        rows = [dict(self.q, kaggle=True, caption='PRIVATE_CAPTION'),
                dict(id='local', engine='kokoro', voice='af_heart', text='LOCAL_ONLY')]
        save('lines.json', rows)
        state = {}
        def simulate(cli, command, *args):
            if command == 'list':
                return 'ok'
            if command == 'push':
                root = Path(args[1])
                meta = read(root / 'kernel-metadata.json')
                self.assertTrue(meta['is_private'])
                self.assertEqual(meta['machine_shape'], 'NvidiaTeslaT4')
                script = (root / 'voice.py').read_text('utf8')
                self.assertNotRegex(script, 'PRIVATE_CAPTION|LOCAL_ONLY|privatename|owner/')
                cfg = ast.literal_eval(ast.parse(script).body[0].value)
                self.assertEqual(cfg['lines'], [{k: v for k, v in self.q.items() if k != 'id'}])
                state.update(cfg)
                return 'Version pushed ' + meta['id']
            if command == 'status':
                return 'KernelWorkerStatus.COMPLETE'
            self.assertEqual(command, 'output')
            folder = Path(args[args.index('-p') + 1])
            wavfile.write(folder / 'take0.wav', 24000, tone(220)[::2].astype(np.float32))
            record = dict(index=0, sha256=sha(folder / 'take0.wav'), revision=state['specs']['qwen3']['revision'])
            save(folder / 'receipt.json', dict(nonce=state['nonce'], device='Tesla T4', files=[record]))
        with patch.object(remote, 'account', return_value='owner'), patch.object(remote.shutil, 'which', return_value='cli'), \
             patch.object(remote, 'invoke', side_effect=simulate), patch.object(engines, 'verify'), \
             patch.object(engines, 'kokoro', return_value=lambda *_: tone(200)):
            voice.record(None, set(), {}, {}, kaggle=True)
            log = sound.recording(rows)
            self.assertFalse(log['offline'])
            self.assertEqual(log['takes'][0]['worker']['device'], 'Tesla T4')
            self.assertNotIn('worker', log['takes'][1])
        with patch.object(remote, 'run') as contact, patch.object(engines, 'verify'), \
             patch.object(engines, 'kokoro', return_value=lambda *_: tone(200)):
            voice.record(None, set(), {}, {}, retry=['local'])
            contact.assert_not_called()
            self.assertEqual(sound.recording(rows)['takes'][0], log['takes'][0])

    def test_mismatched_worker_output_is_rejected(self):
        item = dict(index=0, revision='pin', sha256='0' * 64)
        take = dict(id='a', source=dict(revision='pin', nativeRate=24000))
        wavfile.write('take0.wav', 24000, tone(240)[::2])
        save('receipt.json', dict(nonce='abc', device='Tesla T4', files=[item]))
        for nonce in ('def', 'abc'):
            with self.assertRaises(ValueError):
                remote.collect(self.folder, nonce, [take])
