"""Dialogue contract tests. No network, voice weights or Rhubarb installation required."""

from copy import deepcopy
import os
from pathlib import Path
import subprocess as sp
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from contracts import save, sha
import dialogue as d
import local_voice as voice
import mastering as m
import sound

S = d.RATE


def tone(sec=1.0, hz=220, level=0.27):
    return np.sin(np.arange(round(sec * S)) * 2 * np.pi * hz / S) * level


class Scratch(unittest.TestCase):
    def setUp(self):
        scratch = voice.PROJECT / 'runs/v2'
        scratch.mkdir(parents=True, exist_ok=True)
        folder = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)

    def pair(self, amp=0.27):
        sound.write('a.wav', tone(1, 220, amp))
        sound.write('b.wav', tone(0.8, 440, amp))
        return [dict(id='a', voice='Một', text='Một lần.'), dict(id='b', voice='Hai', text='Hai lần.')]


class Mastering(Scratch):
    def test_quiet_consonants_preserved_and_edges_padded(self):
        core = np.r_[np.repeat(5 / 32768, 1320), tone(0.4), np.repeat(-6 / 32768, 920)]
        y, trim = m.protect_edges(np.pad(core, (S // 3, S // 4)))
        np.testing.assert_array_equal(y[m.PAD : -m.PAD], core)
        self.assertEqual((trim['headSamples'], trim['tailSamples']), (S // 3 - m.PAD, S // 4 - m.PAD))
        self.assertEqual((y[0], y[-1]), (0, 0))
        y, trim = m.protect_edges(np.full(4567, 0.5))
        self.assertEqual(trim['padHead'], m.PAD)
        self.assertLess(np.max(abs(np.diff(y))), 0.005)
        with self.assertRaisesRegex(ValueError, 'empty'):
            m.protect_edges(np.zeros(S))

    def test_75hz_highpass_and_metering(self):
        source = np.pad(tone(1, 25) + tone(1, 500), (9600, 18000))
        sound.write('dry.wav', source)
        info = m.master(Path('dry.wav'), Path('out.wav'), dict(id='voice', text='Thử đếm một hai.'))
        self.assertEqual(info['raw']['sha256'], sha('dry.wav'))
        self.assertEqual(info['sha256'], sha('out.wav'))
        self.assertEqual(info['timeStretch'], 1)
        self.assertEqual(info['mastering']['meter'], 'LUFS')
        self.assertAlmostEqual(info['after']['lufs'], -20, delta=0.25)
        y = sound.pcm('out.wav')[m.PAD : m.PAD + S]
        spectrum = np.abs(np.fft.rfft(y))
        self.assertLess(spectrum[25] / spectrum[500], 0.38)

    def test_loudness_and_true_peak_limiter(self):
        for amp in (0.02, 0.4):
            y, stats, config = m.normalize(tone(level=amp))
            self.assertEqual(y.dtype, np.int16)
            self.assertAlmostEqual(stats['lufs'], -20, delta=0.12)
            self.assertEqual(config['meter'], 'LUFS')
        transient = tone(level=0.035)
        transient[S // 2] = 0.95
        y, stats, config = m.normalize(transient)
        self.assertLessEqual(stats['truePeakDbtp'], m.CEILING)
        self.assertGreater(config['limiterReductionDb'], 0)
        self.assertLess(int(abs(y.astype(float)).max()), 32767)

    def test_short_rms_fallback(self):
        _, post, control = m.normalize(tone(0.18))
        self.assertEqual(control['meter'], 'RMS')
        self.assertAlmostEqual(post['rmsDbfs'], -20, delta=0.15)
        self.assertLessEqual(post['truePeakDbtp'], m.CEILING)

    def test_slot_preserves_pitch_and_rejects_excess(self):
        x = tone(2.2)
        y, speed, algo = m.fit(x, 2 * S, 'a')
        self.assertEqual(len(y), 2 * S)
        self.assertIn(algo, ['rubberband', 'atempo'])
        self.assertTrue(1.1 <= speed <= 1.15)
        f = np.argmax(np.abs(np.fft.rfft(y[S // 2 : S // 2 + S])))
        self.assertLessEqual(abs(f - 220), 1)
        with self.assertRaisesRegex(ValueError, r'a exceeds slot by 1\.2000s'):
            m.fit(x, S, 'a')

    def test_atempo_uses_bounded_retries_without_truncation(self):
        original = m.ffmpeg

        def local(x, *args):
            if args[1].startswith('rubberband'):
                raise sp.CalledProcessError(1, ['ffmpeg'])
            return original(x, *args)

        with patch.object(m, 'ffmpeg', local):
            y, speed, algo = m.fit(tone(2.16), 2 * S, 'a')
        self.assertEqual((len(y), algo), (2 * S, 'atempo'))
        self.assertTrue(1.08 <= speed <= 1.15)
        with patch.object(m, 'ffmpeg', return_value=SimpleNamespace(stdout=bytes(4 * S * 2))):
            with self.assertRaisesRegex(ValueError, 'without truncation'):
                m.fit(tone(1.1), S, 'a')

    def test_preqa_is_advisory(self):
        x = np.r_[tone(0.3), np.zeros(S), tone(0.3)]
        checks, flags = m.check_take('Gì?', x, x)
        self.assertEqual(checks['longestPauseMs'], 1000)
        self.assertTrue({'HOT_START', 'HOT_END', 'LONG_PAUSE', 'SLOW_OR_EXTRA_WORDS'} <= set(flags))
        _, flags = m.check_take('Một hai ba bốn năm sáu bảy tám chín.', tone(), tone())
        self.assertIn('FAST_OR_MISSING_WORDS', flags)
        checks, flags = m.check_take('[cười] Một hai ba bốn.', np.pad(tone(), 2400), tone())
        self.assertEqual((checks['wordUnits'], flags), (4, []))

    def test_asr_local_file_only_and_mismatch(self):
        sound.write('x.wav', tone())
        with self.assertRaises(FileNotFoundError):
            m.asr_check(Path('x.wav'), Path('missing.bin'), 'A')
        model = Path('local model.bin')
        model.write_bytes(b'unit test only')

        def fake(args, **opts):
            self.assertIn('use_gpu=0', args[args.index('-af') + 1])
            self.assertTrue((Path(opts['cwd']) / 'model.bin').exists())
            (Path(opts['cwd']) / 'words.txt').write_text('Xin chào!', encoding='utf8')
            return SimpleNamespace(returncode=0)

        with patch.object(m.sp, 'run', fake):
            check = m.asr_check(Path('x.wav'), model, '[cười] Xin chào.')
            self.assertEqual(check['similarity'], 1)
        with patch.object(m, 'asr_check', return_value=dict(similarity=0.24)):
            report = m.master(Path('x.wav'), Path('y.wav'), dict(id='x', text='Mây bay trên cao.'), model)
            self.assertIn('ASR_MISMATCH', report['flags'])


class Pacing(Scratch):
    def test_defaults_explicit_slot_and_mono_without_empty_stems(self):
        rows = self.pair()
        x = sound.mix(dict(seconds='3'), rows, captions='sidecar')
        self.assertEqual(x['audio']['stems'], ['speech'])
        self.assertEqual(x['cues'][1]['start'], 60000)
        self.assertEqual(sha('mix.wav'), sha('speech.wav'))
        for f in ('sfx.wav', 'bgm.wav', 'font.json', 'reactions.wav'):
            self.assertFalse(Path(f).exists())
        self.assertEqual(d.position(dict(id='a', slot=[0.5, 1.5]), S, 0, 0.2), (24000, 72000))
        self.assertEqual(d.window(dict(slot=[1, 3], maxSeconds=1.5)), (S, 72000))
        self.assertEqual(d.position(dict(id='a', gap=0.1), S, S, 0.2), (52800, 100800))

    def test_bad_windows_and_unintended_overlaps(self):
        for change in [
            dict(slot=[1, 1]),
            dict(slot=[2, 1]),
            dict(slot=[-1, 2]),
            dict(maxSeconds=0),
            dict(at=1, slot=[2, 4]),
            dict(gap=0.1, at=1),
            dict(allowOverlap='true'),
            dict(slot=[1, 1.5]),
            dict(gap=-2),
            dict(at=0.5),
        ]:
            with self.subTest(**change), self.assertRaises(ValueError):
                d.position(dict(id='a', **change), S, S, 0.25)
        rows = self.pair()
        with self.assertRaisesRegex(ValueError, 'overlap'):
            sound.pace([rows[0], dict(rows[1], at=0.5)], 3 * S)
        with self.assertRaisesRegex(ValueError, 'exceeds timeline'):
            sound.pace(rows, S)

    def test_both_overlap_modes_headroom_and_reconstruction(self):
        a, b = self.pair(0.83)
        for when in [dict(at=0.5, allowOverlap=True), dict(gap=-0.5)]:
            x = sound.mix(dict(seconds='2'), [a, dict(b, **when)], captions='sidecar')
            recipe = x['audio']['dialogue']
            self.assertLess(recipe['speechGain'], 1)
            self.assertEqual(recipe['overlaps'], [dict(first='a', second='b', samples=24000)])
            w = sound.pcm('speech.wav')
            self.assertLessEqual(np.max(abs(w)), 0.88)
            expected = recipe['speechGain'] * (sound.pcm('a.wav')[S // 2 :] + sound.pcm('b.wav')[: S // 2])
            np.testing.assert_allclose(w[S // 2 : S], expected, atol=0.00005)
            sound.check_dialogue(x, x['cues'], w, sound.pcm('mix.wav'))
            w[S // 2 : S] = 0
            with self.assertRaisesRegex(ValueError, 'speech sum'):
                sound.check_dialogue(x, x['cues'], w, sound.pcm('mix.wav'))

    def test_legacy_positional_score_srt_and_no_captions(self):
        rows = [
            dict(self.pair()[0], at=0.25, text='Tớ chỉ còn một giọt nước nhỏ xíu và muốn để dành cho ngày mai.')
        ]
        x = sound.mix(
            dict(seconds='2', visual=['scene.py']), rows, tone(2, 440, 0.1), tone(2, 330, 0.1), [], 'review'
        )
        self.assertEqual(x['audio']['stems'], ['speech', 'bgm', 'sfx'])
        self.assertEqual(Path('vi.srt').read_text('utf8').count('-->'), 1)
        x = sound.mix(dict(seconds='2'), rows, captions=False)
        self.assertFalse(x['subtitles'])
        self.assertNotIn('vi.srt', x['additional'] + x['visual'])

    def test_reaction_source_and_audio_must_match(self):
        rows = self.pair()
        sound.write('laugh.wav', tone(0.2, 320))
        events = [dict(id='laugh', path='laugh.wav', after='a', delay=0.02, gain=0.43)]
        x = dict(seconds='3')
        with self.assertRaisesRegex(ValueError, 'explicit source'):
            sound.mix(x, rows, reactions=events)
        meta = dict(
            source='fixture',
            publisher='fixture',
            entity='fixture',
            edition='1',
            channel='session',
            origin='authored',
            kind='audio',
            acquiredAt='2022-01-01T00:00:00Z',
            verdict='PASS',
            evidenceLevel='VERIFIED',
            sha256=sha('laugh.wav'),
            allowed=['copy'],
        )
        x['rights'] = {'laugh.wav': meta}
        with self.assertRaisesRegex(ValueError, 'transformation'):
            sound.mix(x, rows, reactions=events)
        meta['allowed'] = ['mix']
        out = sound.mix(x, rows, reactions=events, captions=False)
        self.assertEqual(out['audio']['stems'], ['speech', 'reactions'])
        self.assertEqual(out['cues'][-1]['start'], 48960)
        save('timeline.json', dict(cues=out['cues']))
        sound.check_dialogue(out, out['cues'][:2], sound.pcm('speech.wav'), sound.pcm('mix.wav'))
        drifted = deepcopy(out['cues'])
        drifted[-1]['delay'] = 0.15
        save('timeline.json', dict(cues=drifted))
        with self.assertRaisesRegex(ValueError, 'reaction window'):
            sound.check_dialogue(out, out['cues'][:2], sound.pcm('speech.wav'), sound.pcm('mix.wav'))
        save('timeline.json', dict(cues=out['cues']))
        sound.write('laugh.wav', tone(0.2, 240))
        with self.assertRaisesRegex(ValueError, 'reaction digest'):
            sound.check_dialogue(out, out['cues'][:2], sound.pcm('speech.wav'), sound.pcm('mix.wav'))
        with self.assertRaisesRegex(ValueError, 'reaction source'):
            sound.mix(x, rows, reactions=events)

    def test_caption_sanitizer_display_text_and_tamper(self):
        row = dict(text='[cười] Mưa [thở dài] rồi [hắng giọng] <|emotion_1|>!')
        self.assertEqual(d.caption_text(row), 'Mưa rồi!')
        self.assertEqual(d.caption_text(dict(row, caption='  ')), 'Mưa rồi!')
        for tag in ['[CƯỜI]', '[thở  dài]', '[hắng giọng]', '[chuckle]', '<|emotion_2|>', '<|emotion_3']:
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, 'technical'):
                sound.subtitles([dict(row, caption='A ' + tag, start=0, end=S)])
        cue = dict(row, start=0, end=S, caption='Mưa số 1')
        self.assertIn('Mưa số 1', sound.subtitles([cue]))
        self.assertNotIn('rồi', sound.subtitles([cue]))
        cue['captionParts'] = [dict(start=0, end=S, text='[thở dài]')]
        with self.assertRaisesRegex(ValueError, 'stale'):
            sound.typeset(Image.new('RGB', (640, 360)), 0.5, [cue])

    def test_caption_split_follows_pause_and_stacks_overlaps(self):
        text = 'Một chiếc lá, hai giọt mưa.'
        wav = np.r_[tone(0.89), np.zeros(16000), tone(0.9)]
        parts = d.caption_parts(text, 120, wav, 16)
        self.assertEqual([c['text'] for c in parts], ['Một chiếc lá,', 'hai giọt mưa.'])
        self.assertTrue(0.89 <= (parts[1]['start'] - 120) / S < 1.24)
        self.assertEqual((parts[0]['start'], parts[1]['end']), (120, len(wav) + 120))
        lines = [
            dict(text=text, captionParts=parts, start=120, end=len(wav) + 120),
            dict(text='Đây!', start=S // 2, end=S),
        ]
        spans = d.blocks(lines)
        self.assertTrue(any('\nĐây!' in c['text'] for c in spans))
        self.assertTrue(all(a['end'] <= b['start'] for a, b in zip(spans, spans[1:])))
        font = 'C:/Windows/Fonts/arialbd.ttf' if os.name == 'nt' else 'DejaVuSans.ttf'
        img = sound.typeset(Image.new('RGB', (640, 360)), 0.8, lines, font)
        self.assertTrue(np.any(np.asarray(img)[:288]))
        self.assertTrue(np.any(np.asarray(img)[288:]))

    def test_caption_split_rejects_unreadable_spans(self):
        with self.assertRaisesRegex(ValueError, 'too little time'):
            d.caption_parts('Một giọt nước đủ rồi.', 0, tone(0.32), 12)


class Integration(Scratch):
    def setUp(self):
        super().setUp()
        self.rows = self.pair()
        self.rows[0]['text'] = 'Một giọt thôi cũng được!'
        save('lines.json', self.rows)
        self.takes = [
            dict(
                **row,
                path=row['id'] + '.wav',
                sha256=sha(row['id'] + '.wav'),
                samples=len(sound.pcm(row['id'] + '.wav')),
            )
            for row in self.rows
        ]
        self.log = dict(
            takeSchema=1,
            takes=self.takes,
            dictionaries={},
            version='fixture',
            script=sha('lines.json'),
            verdict='PASS',
            evidenceLevel='VERIFIED',
        )
        save('voice.json', self.log)

    def test_score_rights_bound_to_review_and_shots(self):
        for f in ('score.py', 'scene.py'):
            Path(f).write_text('# test fixture')
        review = dict(
            voiceLog=sha('voice.json'),
            takes={
                t['id']: dict(sha256=t['sha256'], finding='fixture', verdict='PASS', evidenceLevel='VERIFIED')
                for t in self.takes
            },
        )
        save('listening.json', review)
        authored = {p: 'support' for p in ['lines.json', 'listening.json', 'scene.py', 'score.py']}
        plan = dict(fps='24', cuts=[0, 24, 72], seconds='3')

        def score(x):
            return sound.score(x, creator='fixture', authored=authored, captions='sidecar')

        x = score(plan)
        self.assertNotIn('rights', plan)
        self.assertEqual(set(x['rights']), set(x['visual'] + x['additional']))
        self.assertEqual(x['rights']['a.wav']['sha256'], sha('a.wav'))
        self.assertNotIn('b.wav', x['shotAssets']['s1'])
        self.assertNotIn('a.wav', x['shotAssets']['s2'])
        self.assertIn('b.wav', x['shotAssets']['s2'])
        with self.assertRaisesRegex(ValueError, 'undeclared'):
            score(dict(plan, visual=['scene.py', 'import.jpg']))
        bad = deepcopy(x['cues'])
        bad[1]['gap'] = 0.25
        with self.assertRaisesRegex(ValueError, 'changed dialogue gap'):
            sound.check_dialogue(x, bad, sound.pcm('speech.wav'), sound.pcm('mix.wav'))
        for field, v in [('verdict', 'BLOCKED'), ('sha256', 'changed'), ('finding', '')]:
            changed = deepcopy(review)
            changed['takes']['a'][field] = v
            save('listening.json', changed)
            with self.assertRaisesRegex(ValueError, 'listen again'):
                score(plan)
        save('listening.json', dict(review, voiceLog='changed'))
        with self.assertRaisesRegex(ValueError, 'stale listening'):
            score(plan)

    def mouth(self):
        track = dict(box=[16, 16, 32, 24], atlas='faces.png')
        cue = dict(self.rows[0], start=0, end=S, rate=S, mouth='role', take='a.wav')
        intervals = [dict(start=0, end=0.5, value='D'), dict(start=0.5, end=1, value='X')]
        save('a.mouth.json', dict(source=sha('a.wav'), mouthCues=intervals))
        self.takes[0]['alignment'] = sha('a.mouth.json')
        save('voice.json', self.log)
        return [cue], {'role': track}

    def test_rhubarb_timing_stale_source_and_same_actor_conflict(self):
        cues, tracks = self.mouth()
        at = sound.rhubarb(cues, tracks)
        self.assertEqual([at('role', t) for t in (-0.1, 0, 0.49, 0.5, 1)], ['X', 'D', 'D', 'X', 'X'])
        with self.assertRaisesRegex(ValueError, 'cannot speak twice'):
            sound.rhubarb(cues * 2, tracks)
        with self.assertRaisesRegex(ValueError, 'undeclared'):
            sound.rhubarb(cues, {'other': {}})
        save('a.mouth.json', dict(source=sha('a.wav'), mouthCues=[]))
        with self.assertRaisesRegex(ValueError, 'wrong alignment'):
            sound.rhubarb(cues, tracks)
        self.takes[0]['alignment'] = sha('a.mouth.json')
        save('voice.json', self.log)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            sound.rhubarb(cues, tracks)
        sound.write('a.wav', tone(1, 245))
        with self.assertRaisesRegex(ValueError, 'mouth source'):
            sound.rhubarb(cues, tracks)

    def test_mix_requires_tracks_and_rejects_overwriting_inputs(self):
        with self.assertRaisesRegex(ValueError, 'missing mouth tracks'):
            sound.mix(dict(seconds='3'), [dict(self.rows[0], mouth='a'), self.rows[1]])
        self.assertFalse(Path('speech.wav').exists())
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            sound.mix(dict(seconds='3'), self.rows, reactions=[dict(id='s', path='speech.wav', at=0.4)])
        self.assertFalse(Path('speech.wav').exists())

    def test_real_mp4_wrong_mouth_frame_fails(self):
        cues, tracks = self.mouth()
        sheet = Image.new('RGB', (32 * 9, 24), 'white')
        for i in range(9):
            # Distinct silhouettes with the same background. Encode the pixels before comparing.
            sheet.paste((26, 18, 30), (32 * i + 2, 4, 32 * i + 5 + 3 * i, 20))
        sheet.save('faces.png')
        refs = sound.mouth_sprites(tracks['role'])

        def encode(shapes):
            frames = []
            for shape in shapes:
                img = Image.new('RGB', (64, 64), 'white')
                img.paste(refs[shape], (16, 16))
                frames.append(img.tobytes())
            sp.run(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-y',
                    '-f',
                    'rawvideo',
                    '-pix_fmt',
                    'rgb24',
                    '-s',
                    '64x64',
                    '-r',
                    '4',
                    '-i',
                    'pipe:0',
                    '-c:v',
                    'libx264',
                    '-crf',
                    '12',
                    '-pix_fmt',
                    'yuv420p',
                    'master.mp4',
                ],
                input=b''.join(frames),
                check=True,
            )

        profile = dict(seconds='1', fps='4', width=64, height=64)
        encode('DDXX')
        self.assertEqual(sound.check_rhubarb(profile, cues, tracks)['role']['matched'], 4)
        encode('DXXX')
        with self.assertRaisesRegex(ValueError, 'mouth mismatch role frame 1'):
            sound.check_rhubarb(profile, cues, tracks)
        Image.new('RGB', sheet.size).save('faces.png')
        with self.assertRaisesRegex(ValueError, 'empty mouth atlas'):
            sound.check_rhubarb(profile, cues, tracks)


if __name__ == '__main__':
    unittest.main()
