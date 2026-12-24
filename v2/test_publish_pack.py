"""Publish only from a real studio delivery, with negative cases for stale approvals."""

import os
import shutil
import subprocess as sp
import sys
import tempfile
import unicodedata
import unittest
from fractions import Fraction as Q
from pathlib import Path
from unittest.mock import patch

import audio_preview
import cv2
import numpy as np
import publish_art as art
import publish_kinetic as kinetic
import publish_pack as pack
import reference_guard
import sound
import studio
import test_support as ts
from contracts import read, save, sha
from PIL import Image


def fixture(folder):
    x = ts.plan(folder / 'work')
    # Read the same local narration fixture used by the audio tests. Never write to jobs.
    shutil.copyfile(ts.base / 'jobs/moon/revisions/r2/variants/main/story.wav', 'line.wav')
    take = sound.pcm('line.wav')
    speech = np.pad(take, (12000, 3 * 48000 - 12000 - len(take)))
    sound.write('speech.wav', speech, exact=True)
    shutil.copyfile('speech.wav', 'mix.wav')
    c = {
        'id': 'intro',
        'text': 'Năm nhuận có gì?',
        'rate': 48000,
        'start': 12000,
        'end': 12000 + len(take),
        'take': 'line.wav',
    }
    Path('vi.srt').write_text(sound.subtitles([c]), encoding='utf8')
    Path('storyboard.md').write_text('# Chuyện tháng hai · R1\n', encoding='utf8')
    x.update(
        width=320,
        height=180,
        fps='12',
        seconds='3',
        cues=[c],
        audio={
            'codec': 'aac',
            'rate': 48000,
            'channels': 1,
            'stems': ['speech'],
            'syncMs': 20,
            'lufs': [-36, -9],
            'truePeakMax': 0,
        },
        subtitles={'mode': 'sidecar', 'path': 'vi.srt'},
        additional=['mix.wav', 'speech.wav', 'line.wav', 'vi.srt'],
    )
    for name in x['additional']:
        x['rights'][name] = ts.meta(
            name, kind='text' if name.endswith('.srt') else 'audio', license='UNKNOWN'
        )
    save('settings.json', x)
    ts.start()
    ts.accept()
    studio.here = folder / 'runner'
    shutil.copytree(studio.root / 'tools', studio.here)
    dest = studio.here / 'jobs/fixture'
    studio.deliver([studio.root], dest)
    return dest / 'revisions/r1/variants/main'


class PackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=ts.scratch)
        cls.addClassCleanup(tmp.cleanup)
        cls.home = Path(tmp.name)
        guard = patch.object(reference_guard, 'ROOT', cls.home / 'reference')
        guard.start()
        cls.addClassCleanup(guard.stop)
        old = Path.cwd(), studio.root, studio.here, sys.modules.get('scene')
        try:
            cls.package = fixture(cls.home)
        finally:
            os.chdir(old[0])
            studio.root, studio.here = old[1:3]
            sys.modules.pop('scene', None)
            if old[3] is not None:
                sys.modules['scene'] = old[3]

    def clone(self):
        tmp = tempfile.TemporaryDirectory(dir=self.home)
        self.addCleanup(tmp.cleanup)
        return shutil.copytree(self.package, Path(tmp.name) / 'package')

    def test_no_manifest_and_wrong_trusted_seal(self):
        with self.assertRaisesRegex(ValueError, 'manifest.json'):
            pack.build(self.home, self.home / 'never')
        with self.assertRaisesRegex(ValueError, 'manifest digest'):
            pack.build(self.package, self.home / 'never', manifest_sha256='0' * 64)
        self.assertFalse((self.home / 'never').exists())

    def test_master_and_failed_review_are_blocked_before_export(self):
        pkg = self.clone()
        (pkg / 'master.mp4').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'master digest'):
            pack.build(pkg, self.home / 'never')
        for name in ['approval.json', 'technical.json']:
            with self.subTest(file=name):
                pkg = self.clone()
                save(pkg / name, dict(read(pkg / name), verdict='BLOCKED'))
                m = read(pkg / 'manifest.json')
                m['files'][name] = sha(pkg / name)
                save(pkg / 'manifest.json', m)
                with self.assertRaisesRegex(ValueError, 'not approved'):
                    pack.build(pkg, self.home / 'never')
        self.assertFalse((self.home / 'never').exists())

    def test_stale_evidence_even_with_rehashed_inventory(self):
        pkg = self.clone()
        save(pkg / 'observations.json', dict(read(pkg / 'observations.json'), extra='changed'))
        m = read(pkg / 'manifest.json')
        m['files']['observations.json'] = sha(pkg / 'observations.json')
        save(pkg / 'manifest.json', m)
        with self.assertRaises(ValueError):
            pack.build(pkg, self.home / 'never')
        self.assertFalse((self.home / 'never').exists())

    def test_manifest_must_match_live_gate_identity(self):
        pkg = self.clone()
        save(pkg / 'manifest.json', dict(read(pkg / 'manifest.json'), jobId='other'))
        with self.assertRaisesRegex(ValueError, 'manifest identity'):
            pack.approved(pkg)

    def test_pending_and_unlisted_asset_rejected(self):
        pkg = self.clone()
        fake = pkg.rename(pkg.with_name('pack.pending'))
        with self.assertRaisesRegex(ValueError, 'delivered manifest'):
            pack.approved(fake)
        pkg = self.clone()
        (pkg / 'rogue.txt').write_text('unlisted')
        with self.assertRaisesRegex(ValueError, 'inventory'):
            pack.approved(pkg)

    def test_mismatched_plan_cannot_leave_a_partial_output(self):
        out = self.home / 'unfinished'
        with self.assertRaisesRegex(ValueError, 'different master'):
            pack.build(self.package, out, {'masterSha256': '1' * 64})
        self.assertFalse(out.exists())
        self.assertFalse(list(self.home.glob('.publish-*')))

    def test_no_overwrite_or_output_inside_package(self):
        for dest in (self.package / 'inside', self.home, ts.base / 'jobs' / 'never'):
            with self.subTest(dest=dest), self.assertRaisesRegex(ValueError, 'output folder'):
                pack.build(self.package, dest)

    def test_kinetic_pack_is_playable_and_gated(self):
        out = self.home / 'word-output'
        plan = {'highlights': [{'mode': 'blur', 'captionMode': 'kinetic'}]}
        doc = pack.build(self.package, out, plan)
        short = doc['shorts'][0]
        self.assertEqual(short['captionMode'], 'kinetic')
        self.assertEqual(short['preview']['path'], 'previews/short-01-kinetic-vscode.mp4')
        self.assertEqual(short['technical']['rate'], 48000)
        self.assertEqual(short['technical']['lagSamples'], 0)
        self.assertEqual(doc['rights']['status'], pack.HOLD)
        self.assertEqual(doc['sourceGate'], 'PASS')
        ass = out / short['ass']
        self.assertEqual(sha(ass), short['assSha256'])
        self.assertIn(short['ass'], (out / 'publish.md').read_text('utf8'))
        self.assertEqual(short['ass'], doc['platforms']['Reels']['videos'][0]['ass'])
        self.assertEqual(
            audio_preview.video_hash(out / short['path']),
            audio_preview.video_hash(out / short['preview']['path']),
        )
        # Parse with FFmpeg, then look at the actual decoded pixels, including idle frames.
        codec = (
            sp.check_output(
                ['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', ass]
            )
            .decode()
            .strip()
        )
        self.assertEqual(codec, 'ass')
        expected = {}
        for row in short['captions']:
            for word in row['words']:
                for i in range(*word['frames']):
                    expected[i] = word['text']
        camera = cv2.VideoCapture(str(out / short['path']))
        seen = {}
        try:
            for i in range(short['technical']['frames']):
                ok, frame = camera.read()
                self.assertTrue(ok)
                b, g, r = cv2.split(frame[890:1080])
                _, xs = np.where((b < 130) & (g > 145) & (r > 210))
                self.assertEqual(len(xs) > 40, i in expected, f'wrong emphasis on frame {i}')
                if i in expected:
                    seen.setdefault(expected[i], float(xs.mean()))
        finally:
            camera.release()
        self.assertEqual(list(seen), ['Năm', 'nhuận', 'có', 'gì?'])
        self.assertEqual(list(seen.values()), sorted(seen.values()))

    def test_phrase_default_and_override_are_identical(self):
        args = {'highlights': [{'start': 0, 'end': 2, 'width': 720}]}
        a = pack.build(self.package, self.home / 'phrase-default', args)
        b = pack.build(
            self.package,
            self.home / 'phrase-override',
            dict(args, captionMode='kinetic'),
            caption_mode='phrase',
        )
        self.assertEqual(a['shorts'], b['shorts'])
        self.assertNotIn('ass', a['shorts'][0])
        self.assertEqual(a['shorts'][0]['path'], 'shorts/short-01.mp4')
        self.assertFalse(list((self.home / 'phrase-override').rglob('*.ass')))

    def test_export_both_modes_and_verify_media(self):
        src = self.package
        seal = sha(src / 'manifest.json')
        plan = {
            'highlights': [
                {'start': '0', 'end': '4/3', 'mode': 'blur', 'headline': 'Năm nhuận'},
                {'start': '5/4', 'end': '3', 'mode': 'crop', 'width': 1080, 'focusX': 0},
            ],
            'covers': [{'title': 'NĂM\nNHUẬN', 'frame': 1}, {'title': 'THÁNG HAI', 'kicker': 'ĐỐ VUI'}],
            'hashtags': ['Năm nhuận', 'Đố vui'],
        }
        out = self.home / 'local'
        pack.build(src / 'manifest.json', out, plan, manifest_sha256=seal)
        moved = out.rename(self.home / 'moved')
        doc = read(moved / 'publish.json')
        self.assertEqual(doc['sourceGate'], 'PASS')
        self.assertEqual(doc['manifestSha256'], seal)
        self.assertEqual(sha(src / 'manifest.json'), seal)
        self.assertEqual(sha(moved / doc['horizontal']['path']), sha(src / 'master.mp4'))
        self.assertEqual(sha(moved / doc['horizontal']['srt']), sha(src / 'vi.srt'))
        self.assertEqual(doc['rights']['status'], pack.HOLD)
        self.assertIn('line.wav', doc['rights']['unknown'])
        self.assertEqual(len(doc['rights']['credits']), 5)
        self.assertEqual(doc['asciiHashtags'], ['#NamNhuan', '#DoVui'])
        self.assertEqual(doc['chapters'][0]['frames'], [0, 36])
        self.assertEqual({x['title'] for x in doc['copy']}, {'Chuyện tháng hai', 'Năm nhuận có gì?'})
        self.assertEqual(set(doc['platforms']), {'YouTube', 'YouTube Shorts', 'TikTok', 'Reels', 'Facebook'})
        for key in ['publish.md', 'publish.json']:
            data = (moved / key).read_text(encoding='utf8')
            self.assertNotIn(str(self.home), data)
            self.assertNotRegex(data, r'(?i)[a-z]:[/\\]')
            self.assertIn(pack.HOLD, data)
            self.assertNotIn('MUST WATCH', data.upper())
        for route in doc['platforms'].values():
            self.assertEqual(len(route['covers']), 2)
            for entry in route['videos']:
                self.assertTrue(all((moved / path).is_file() for path in entry.values()))
        self.assertEqual(len(doc['covers']), 4)
        for item in doc['covers']:
            with Image.open(moved / item['path']) as img:
                self.assertEqual(img.size, (1280, 720) if item['kind'] == 'thumbnail' else (720, 1280))
                for line in item['text']:
                    x, y, r, b = line['box']
                    self.assertTrue(0 < x < r < img.width and 0 < y < b < img.height)
                    self.assertGreaterEqual(line['contrast'], 4.5)
        self.assertEqual(len(doc['shorts']), 2)
        for idx, item in enumerate(doc['shorts']):
            srcfile = moved / item['path']
            listen = moved / item['preview']['path']
            v, a = audio_preview.streams(srcfile)
            self.assertEqual((v['width'], v['height']), [(720, 1280), (1080, 1920)][idx])
            self.assertEqual((a['codec_name'], a['sample_rate']), ('aac', '48000'))
            self.assertEqual(item['technical']['frames'], [16, 21][idx])
            self.assertLessEqual(abs(item['technical']['lagSamples']), 96)
            self.assertLessEqual(item['technical']['dBTP'], 0)
            self.assertEqual(audio_preview.streams(listen)[1]['codec_name'], 'mp3')
            self.assertEqual(audio_preview.video_hash(srcfile), audio_preview.video_hash(listen))
            self.assertEqual(len(item['captions']), 1)
            line = item['captions'][0]
            self.assertTrue(line['clipped'])
            self.assertLessEqual(line['ms'][1] * 48, line['samples'][1])
            self.assertLessEqual(line['ms'][1], float(a['duration']) * 1000 + 0.1)
            self.assertEqual((moved / item['srt']).read_text('utf8'), pack.srt(item['captions']))
        self.assertEqual(doc['shorts'][1]['captions'][0]['ms'][0], 0)
        self.assertLess(doc['shorts'][1]['captions'][0]['ms'][1], 1400)
        # The orange mark in the left fifth must survive a left-focused crop.
        camera = cv2.VideoCapture(str(moved / doc['shorts'][1]['path']))
        try:
            ok, frame = camera.read()
            self.assertTrue(ok)
            self.assertGreater(int(frame[250, 380, 2]), 200)
        finally:
            camera.release()


class WordTiming(unittest.TestCase):
    def setUp(self):
        # Nonplayable measurement fixtures: unequal blocks of energy with known silence.
        self.profile = {'seconds': '7', 'fps': '30000/1001'}
        self.span = pack.window({}, self.profile)
        self.voice = np.zeros(7 * 48000)
        self.blocks = [
            (105, 285),
            (385, 745),
            (845, 1075),
            (1625, 1875),
            (1985, 2225),
            (2295, 2655),
            (2775, 2945),
        ]
        for a, b in self.blocks:
            self.voice[48 * a : 48 * b] = 0.12
        self.cue = {
            'id': 'a',
            'text': 'Nắng lên rồi. Đã thấy biển chưa?',
            'rate': 48000,
            'start': 0,
            'end': 7 * 48000,
        }

    def rows(self, cues=None, span=None, wave=None):
        return kinetic.captions(
            cues if cues is not None else [self.cue],
            span or self.span,
            self.voice if wave is None else wave,
            pack.speech_bounds,
        )

    def test_word_times_ignore_music_tail_and_respect_internal_silence(self):
        rows = self.rows()
        self.assertEqual([r['text'] for r in rows], ['Nắng lên rồi.', 'Đã thấy biển chưa?'])
        words = [w for r in rows for w in r['words']]
        self.assertEqual(len(words), len(self.blocks))
        for word, (a, b) in zip(words, self.blocks):
            self.assertEqual(word['samples'], [a * 48, b * 48])
            start, stop = word['cs']
            self.assertGreaterEqual(start * 10, a)
            self.assertLessEqual(stop * 10, b)
            self.assertLess(b - stop * 10, 45)
            self.assertLessEqual(Q(word['frames'][1]) / Q(self.span['fps']), Q(b, 1000))
        self.assertLessEqual(rows[-1]['ms'][1], 2945)
        self.assertGreater(7000 - rows[-1]['ms'][1], 3100)
        self.assertEqual(rows, self.rows(wave=np.column_stack((self.voice, self.voice * 0.3))))

    def test_never_merge_neighbouring_cues_or_approved_fragments(self):
        first = dict(self.cue, text='Nắng lên rồi', end=48000 * 14 // 10)
        last = dict(self.cue, id='b', start=first['end'], text='Đã thấy biển chưa')
        rows = self.rows([first, last])
        self.assertEqual([(r['cue'], r['text']) for r in rows], [('a', first['text']), ('b', last['text'])])
        self.assertLessEqual(rows[0]['samples'][1], first['end'])
        self.assertGreaterEqual(rows[1]['samples'][0], last['start'])
        as_parts = dict(
            self.cue,
            text=first['text'] + ' ' + last['text'],
            captionParts=[{k: cue[k] for k in ('start', 'end', 'text')} for cue in [first, last]],
        )
        self.assertEqual([r['text'] for r in self.rows([as_parts])], [first['text'], last['text']])

    def test_clip_is_intersected_after_alignment(self):
        span = pack.window({'start': '.5', 'end': '2.51'}, self.profile)
        a, b = span['samples']
        original = [w for r in self.rows() for w in r['words']]
        rows = self.rows(span=span)
        self.assertTrue(all(r['clipped'] for r in rows))
        clipped = [w for r in rows for w in r['words']]
        self.assertEqual([w['text'] for w in clipped], ['lên', 'rồi.', 'Đã', 'thấy', 'biển'])
        for w in clipped:
            x, y = next(item['samples'] for item in original if item['text'] == w['text'])
            self.assertEqual(w['samples'], [max(a, x) - a, min(b, y) - a])
            self.assertLessEqual(w['cs'][1] * 480, b - a)

    def test_changing_the_pause_moves_the_next_word(self):
        later = self.voice.copy()
        later[48000:] = 0
        later[: 48000 * 3 // 2] = self.voice[: 48000 * 3 // 2]
        later[48000 * 2 :] = self.voice[48000 * 3 // 2 : -24000]
        start = self.rows()[1]['words'][0]['samples'][0]
        shifted = self.rows(wave=later)
        self.assertEqual(shifted[1]['words'][0]['samples'][0], start + 24000)
        self.assertEqual(shifted[0], self.rows()[0])

    def test_groups_are_bounded_without_padding_short_sentences(self):
        for n in range(1, 58):
            stream = [{'text': str(i), 'samples': [i * 1000, (i + 1) * 1000]} for i in range(n)]
            parts = kinetic.groups(stream)
            self.assertEqual([w for part in parts for w in part], stream)
            self.assertTrue(all(min(3, n) <= len(part) <= 5 for part in parts))
        short = dict(self.cue, text='Ơ! Thật sao? Đã thấy biển chưa?')
        self.assertEqual([len(r['words']) for r in self.rows([short])], [1, 2, 4])

    def test_export_uses_nfc_and_ass_color_resets(self):
        for w, h in [(720, 1280), (1080, 1920)]:
            rows = self.rows([dict(self.cue, text=unicodedata.normalize('NFD', self.cue['text']))])
            ass = kinetic.ass(rows, (w, h), art.font_file())
            self.assertIn(f'PlayResX: {w}', ass)
            self.assertIn(f'PlayResY: {h}', ass)
            self.assertTrue(unicodedata.is_normalized('NFC', ass))
            events = [s for s in ass.splitlines() if ',active,' in s]
            expected = self.cue['text'].split()
            self.assertEqual(len(events), len(expected))
            for ev, word in zip(events, expected):
                self.assertIn(r'{\1c&H48DDFF&}' + word + r'{\1c&HF2FDFF&}', ev)
                self.assertEqual(ev.count(r'{\1c&H48DDFF&}'), 1)
            self.assertNotIn('chưa?', events[2])
            self.assertNotIn('rồi.', events[3])
            self.assertNotIn('Nắng', events[-1])
            self.assertEqual(kinetic.timestamp(360012), '1:00:00.12')

    def test_missing_or_conflicting_timing_never_falls_back_to_scene_duration(self):
        for wave, cues in [
            (None, [self.cue]),
            (self.voice * 0, [self.cue]),
            (self.voice, [dict(self.cue, rate=22050)]),
            (self.voice, [self.cue, dict(self.cue, id='b')]),
            (self.voice, []),
        ]:
            with self.subTest(cues=cues), self.assertRaises(ValueError):
                kinetic.captions(cues, self.span, wave, pack.speech_bounds)
        with self.assertRaisesRegex(ValueError, 'captionMode'):
            pack.short(None, None, 1, {'captionMode': 'blind'}, None, None, None, None)
        with self.assertRaisesRegex(ValueError, 'no visible'):
            self.rows(span=pack.window({'start': '4'}, self.profile))
        for text in [r'{\p1}vẽ', r'a\Nb', 'Việt\nDialogue: 1,0', r'\fnArial']:
            with self.assertRaisesRegex(ValueError, 'unsafe'):
                kinetic.tokenize(text)

    def test_punctuation_is_not_a_syllable(self):
        self.assertEqual(kinetic.tokenize('— Ồ!Thế à? Đúng rồi.'), ['— Ồ!', 'Thế', 'à?', 'Đúng', 'rồi.'])
        self.assertEqual(kinetic.tokenize('Tháng 3.14.Đến rồi!'), ['Tháng', '3.14.', 'Đến', 'rồi!'])
        rows = self.rows([dict(self.cue, text='Nắng lên rồi.Đã thấy biển chưa?')])
        self.assertEqual([r['text'] for r in rows], ['Nắng lên rồi.', 'Đã thấy biển chưa?'])

    def test_dialogue_dashes_and_quotes_preserve_sentence_boundaries(self):
        for line, expected in [
            ('Nắng lên rồi! — Đã thấy biển chưa?', ['Nắng lên rồi!', '— Đã thấy biển chưa?']),
            ('“Nắng lên rồi.”“Đã thấy biển chưa?”', ['“Nắng lên rồi.”', '“Đã thấy biển chưa?”']),
            ('Nắng lên rồi…“Đã thấy biển chưa?”', ['Nắng lên rồi…', '“Đã thấy biển chưa?”']),
            ('Nắng lên rồi! ⭐ Đã thấy biển chưa?', ['Nắng lên rồi! ⭐', 'Đã thấy biển chưa?']),
        ]:
            with self.subTest(line=line):
                rows = self.rows([dict(self.cue, text=line)])
                self.assertEqual([row['text'] for row in rows], expected)
                self.assertEqual([len(row['words']) for row in rows], [3, 4])
                self.assertLessEqual(rows[0]['ms'][1], self.blocks[2][1])
                self.assertGreaterEqual(rows[1]['ms'][0], self.blocks[3][0])

    def test_no_overshoot_across_rates_and_non_aligned_samples(self):
        for rate in ('24', '30000/1001', '30', '60', '60000/1001'):
            span = pack.window({}, dict(self.profile, fps=rate))
            words = kinetic.timed_words(['Đi.', 'Về.'], [(1199, 18511), (18910, 49799)], span)
            self.assertEqual(len(words), 2)
            for w in words:
                self.assertLessEqual(w['cs'][1] * 480, w['samples'][1])
                self.assertGreaterEqual(w['cs'][0] * 480, w['samples'][0])
                self.assertLessEqual(w['frames'][1] / Q(rate), Q(w['samples'][1], 48000))
            self.assertLessEqual(words[0]['cs'][1], words[1]['cs'][0])

    def test_ass_turns_off_at_exact_centisecond_in_decoded_frames(self):
        # At 60 fps libass can see frame 459 (7.65 s) as 7649.999... ms and show a stale word.
        span = pack.window({}, {'fps': '60', 'seconds': '8'})
        words = kinetic.timed_words(['Đợi.'], [(360000, 367200)], span)
        self.assertEqual(words[0]['frames'], [450, 459])
        text = kinetic.ass([{'text': 'Đợi.', 'words': words}], (180, 320), art.font_file())
        with tempfile.TemporaryDirectory(dir=pack.RUNS) as tmp:
            directory = Path(tmp)
            (directory / 'words.ass').write_text(text, encoding='utf8')
            (directory / 'fonts').mkdir()
            shutil.copyfile(art.font_file(), directory / 'fonts/label.ttf')
            pixels = sp.check_output(
                [
                    *pack.FF,
                    '-f',
                    'lavfi',
                    '-i',
                    'color=black:size=180x320:rate=60',
                    '-vf',
                    kinetic.burn_filter('60') + ',trim=start_frame=449:end_frame=461',
                    '-fps_mode',
                    'passthrough',
                    '-pix_fmt',
                    'rgb24',
                    '-f',
                    'rawvideo',
                    '-',
                ],
                cwd=tmp,
            )
        frames = np.frombuffer(pixels, dtype=np.uint8).reshape(-1, 320, 180, 3)
        visible = np.max(frames[:, :, :, 0], axis=(1, 2)) > 150
        self.assertEqual(visible.tolist(), [False] + [True] * 9 + [False] * 2)

    def test_unmeasurable_highlight_and_ass_overflow(self):
        with self.assertRaisesRegex(ValueError, 'too short'):
            kinetic.timed_words(['Gấp!'], [(100, 200)], self.span)
        row = self.rows()[0]
        row['text'] = 'Đ' * 200
        with self.assertRaisesRegex(ValueError, 'overflow'):
            kinetic.ass([row], (720, 1280), art.font_file())


class PublishingRules(unittest.TestCase):
    def test_vietnamese_hashtags_preserve_letters_and_normalize(self):
        phrase = unicodedata.normalize('NFD', 'Năm nhuận, đèn đỏ!')
        self.assertEqual(pack.hashtag(phrase), '#NămNhuậnĐènĐỏ')
        self.assertEqual(pack.hashtag(phrase, ascii_only=True), '#NamNhuanDenDo')
        self.assertEqual(pack.hashtag('#Đắk Lắk', ascii_only=True), '#DakLak')
        with self.assertRaises(ValueError):
            pack.hashtag('###')

    def test_exact_fractional_frame_window_and_padded_dialogue(self):
        span = pack.window({'start': '0.333', 'end': '1.336'}, {'fps': '30000/1001', 'seconds': '2'})
        self.assertEqual(span['frames'], [10, 40])
        self.assertEqual(span['samples'], [16016, 64064])
        c = {'id': 'voice', 'rate': 48000, 'start': 24000, 'end': 61000, 'text': '[cười] Mưa rồi!'}
        wav = np.zeros(96000)
        wav[24113:43231] = 0.3
        result = pack.captions([c], span, wav)
        self.assertEqual(len(result), 1)
        line = result[0]
        self.assertEqual(line['text'], 'Mưa rồi!')
        self.assertEqual(line['samples'], [24113 - 16016, 43231 - 16016])
        self.assertEqual(line['ms'], [169, 566])
        self.assertEqual(line['frames'], [6, 16])
        self.assertFalse(line['clipped'])
        self.assertIn('00:00:00,169 --> 00:00:00,566', pack.srt(result))
        self.assertEqual(pack.captions([dict(c, start=72000, end=96000)], span, wav), [])
        with self.assertRaisesRegex(ValueError, 'silent'):
            pack.captions([c], span, wav * 0)

    def test_end_between_frames_never_extends_speech(self):
        span = pack.window({}, {'fps': '30', 'seconds': '5/4'})
        self.assertEqual(span['frames'], [0, 38])
        self.assertEqual(span['samples'], [0, 60000])
        self.assertEqual(span['tailPadSamples'], 800)
        item = pack.captions([{'start': 48000, 'end': 60000, 'text': 'Dừng.', 'rate': 48000}], span)[0]
        self.assertEqual(item['ms'], [1000, 1250])
        self.assertEqual(item['frames'], [30, 37])

    def test_simultaneous_cues_and_partial_boundaries(self):
        span = pack.window({'start': '.5', 'end': '1.75'}, {'fps': '24', 'seconds': '2'})
        rows = [
            {'id': 'a', 'start': 0, 'end': 48000, 'rate': 48000, 'text': 'Mưa rồi.'},
            {'id': 'b', 'start': 36000, 'end': 96000, 'rate': 48000, 'text': 'Thật sao?'},
        ]
        result = pack.captions(rows, span)
        self.assertEqual([r['frames'] for r in result], [[0, 6], [6, 12], [12, 30]])
        self.assertEqual(result[1]['text'], 'Mưa rồi.\nThật sao?')
        self.assertEqual([r['clipped'] for r in result], [True, False, True])
        self.assertEqual(result[-1]['ms'][1], 1250)

    def test_reject_empty_overflow_and_invalid_focus(self):
        for start, end in [(-1, 1), (0, 3), (1, 1), (1, 1.001)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                pack.window({'start': start, 'end': end}, {'seconds': '2', 'fps': '30'})
        with self.assertRaises(ValueError):
            pack.framing('crop', 1.01, 720, 1280)
        for value in ['MUST WATCH', '{{title}}', '<img>', ' ']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                pack.clean(value)
        with self.assertRaisesRegex(ValueError, 'overflow'):
            art.cover(Image.new('RGB', (320, 180), 'white'), 'Đ' * 100, 0, art.font_file())

    def test_no_baked_subtitle_duplicates_or_mixed_modes(self):
        for spec, subs in [
            ({}, {'mode': 'burned'}),
            ({'mode': 'blur', 'focusX': 0.5}, False),
            ({'mode': 'crop', 'headline': 'Đố vui'}, False),
        ]:
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                pack.short(
                    None,
                    None,
                    0,
                    spec,
                    {'width': 1280, 'height': 720, 'audio': True, 'subtitles': subs},
                    [],
                    None,
                    None,
                )

    def test_portability_and_private_provenance(self):
        for path in [
            r'C:\Users\someone',
            r'..\outside',
            r'//machine/file',
            'file:///etc/data',
            '/tmp/data',
            'D:/local/file',
            '../archive',
            'https://name@example.org/f',
            'https://example.org/?token=1',
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                pack.portable(path)
        self.assertEqual(pack.portable('https://example.org/ref'), 'https://example.org/ref')
        info = pack.attribution(
            {'publication': 'NOT_ASSESSED', 'scope': 'internal'},
            {'assets': [{'id': 'a', 'source': 'C:/personal/voice.wav', 'license': 'MIT'}]},
        )
        self.assertEqual(info['status'], pack.HOLD)
        self.assertNotIn('personal', info['credits'][0]['source'])
        self.assertEqual(info['credits'][0]['internalOnly'], ['source'])

    def test_unknown_alone_and_unassessed_alone_both_hold(self):
        for license_, status in [('UNKNOWN', 'VERIFIED'), (None, 'VERIFIED'), ('MIT', 'NOT_ASSESSED')]:
            with self.subTest(license=license_, status=status):
                info = pack.attribution(
                    {'publication': status, 'scope': 'public'},
                    {'publication': 'VERIFIED', 'assets': [{'id': 'source', 'license': license_}]},
                )
                self.assertEqual(info['status'], pack.HOLD)
                self.assertTrue(info['confirm'])
                self.assertEqual(info['unknown'], [] if license_ == 'MIT' else ['source'])

    def test_timeline_ignores_secondary_layers_and_checks_edl(self):
        tl = {
            'primary': 'main',
            'cues': [{'id': 'intro', 'text': 'Thử xem!'}],
            'shots': [
                {'id': i, 'track': t, 'in': a, 'out': b, 'cues': c}
                for i, t, a, b, c in [
                    ('title', 'overlay', 0, 180, []),
                    ('b', 'main', 96, 180, []),
                    ('a', 'main', 0, 96, ['intro']),
                ]
            ],
        }
        fps = Q(30000, 1001)
        rows = pack.chapters(tl, fps, {'b': 'Kết quả'})
        self.assertEqual([r['title'] for r in rows], ['Thử xem!', 'Kết quả'])
        self.assertEqual(rows[1]['timestamp'], '00:00:03.203')
        self.assertEqual(Q(rows[1]['start']), 96 / fps)
        with patch.object(
            pack.montage,
            'schedule',
            return_value=[
                {'frames': [0, 96], 'tracks': [(0, 0)]},
                {'frames': [96, 180], 'tracks': [(0, 96), (1, 0)]},
            ],
        ):
            edl = {'fps': str(fps), 'shots': [{'clip': 'one'}, {'clip': 'two'}]}
            item = pack.chapters(tl, fps, {}, edl)[1]
            self.assertEqual((item['transition'], item['clips']), ('crossfade', ['one', 'two']))
            tl['shots'][1]['in'] += 1
            with self.assertRaisesRegex(ValueError, 'disagree'):
                pack.chapters(tl, fps, {}, edl)

    def test_caption_wrap_keeps_phrases_and_explicit_speakers(self):
        for w in (720, 1080):
            for text, expected in [
                ('Nhìn kỹ nhé. Một con mắt xanh!', ['Nhìn kỹ nhé.', 'Một con mắt xanh!']),
                ('Còn trên mỏm đá này thì sao?', ['Còn trên mỏm đá này', 'thì sao?']),
                ('Hóa ra, đó là một con cá cần câu.', ['Hóa ra, đó là', 'một con cá cần câu.']),
                ('Ở đâu?\nNgay kia!', ['Ở đâu?', 'Ngay kia!']),
            ]:
                with self.subTest(width=w, text=text):
                    _, rows, _, _ = art.layout(
                        text,
                        art.font_file(),
                        round(w * 0.062),
                        round(w * 0.036),
                        round(w * 0.82),
                        round(w * 0.30),
                        3,
                        caption=True,
                    )
                    self.assertEqual([line for line, _ in rows], expected)

    def test_light_source_contrast_and_vietnamese_diacritics(self):
        frame = Image.new('RGB', (640, 360), 'white')
        for portrait in (False, True):
            card, checks = art.cover(
                frame, 'ĐẮK LẮK\nMÙA NƯỚC', 1, art.font_file(), portrait=portrait, kicker='ĐIỂM HẸN'
            )
            self.assertEqual(card.size, (720, 1280) if portrait else (1280, 720))
            self.assertGreaterEqual(checks['minimumContrast'], 4.5)
            self.assertEqual(' '.join(x['text'] for x in checks['text']), 'ĐIỂM HẸN ĐẮK LẮK MÙA NƯỚC')


if __name__ == '__main__':
    unittest.main()
