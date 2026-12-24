"""Local word emphasis for delivered dialogue. All input positions are 48 kHz sample indices."""

import itertools
import math
import re
import unicodedata
from fractions import Fraction as Q

import dialogue
import numpy as np
from contracts import need, tick
from scipy.ndimage import maximum_filter1d

RATE = dialogue.RATE
HOP = RATE // 200  # 5 ms
STOP = re.compile(r'[.!?…][^\w]*$')


def tokenize(text):
    """Vietnamese uses whitespace between spoken syllables. Keep attached punctuation and NFC."""
    text = unicodedata.normalize('NFC', text)
    need(not re.search(r'[{}\\\x00-\x1f]', text), 'unsafe ASS caption')
    # Also catch missing whitespace after sentence punctuation without splitting decimal numbers.
    text = re.sub(r"""[.!?…]+[”’»)"'\]]*(?=[“‘«(\[—–-]*[^\W\d_])|[!?…]+(?=\d)""", r'\g<0> ', text)
    words = []
    prefix = ''
    for word in text.split():
        if any(c.isalnum() for c in word):
            words.append(prefix + word)
            prefix = ''
        elif not words or prefix or (STOP.search(words[-1]) and word[0] in '—–-“‘«(['):
            # A dialogue dash introduces the next line. It never counts as a spoken word.
            prefix += word + ' '
        else:
            words[-1] += ' ' + word
    need(words, 'nonverbal caption')
    if prefix:
        words[-1] += ' ' + prefix.rstrip()
    return words


def weight(token):
    # A light prior for hyphenated/foreign words, not a dictionary of pronunciations.
    bare = ''.join(c for c in unicodedata.normalize('NFD', token.casefold()) if not unicodedata.combining(c))
    nuclei = len(re.findall('[aeiouy]+', bare))
    tail = token.rstrip('”’»)"').endswith(('.', ',', '!', '?', ':', ';', '…'))
    stop = bare.rstrip('.,!?;:…').endswith(('t', 'p', 'c', 'ch'))
    return 1 + 0.65 * max(0, nuclei - 1) + (0.38 if tail else 0) - (0.14 if stop else 0)


def align(wave, start, end, words):
    """Find ordered energy valleys by dynamic programming on active speech time, excluding pauses."""
    pcm = wave[start:end]
    if pcm.ndim == 2:
        pcm = np.abs(pcm).max(axis=1)
    chunks = np.pad(pcm, (0, -len(pcm) % HOP)).reshape(-1, HOP)
    energy = np.sqrt((chunks**2).mean(axis=1))
    need(len(energy) and np.isfinite(energy).all() and energy.max() > 1e-5, 'silent kinetic speech')
    active = np.ones(len(energy), dtype=bool)
    quiet = energy < min(0.010, 0.075 * energy.max())
    for a, b in np.flatnonzero(np.diff(np.r_[False, quiet, False].astype(int))).reshape(-1, 2):
        if b - a >= 12:
            active[a:b] = False
    idx = np.flatnonzero(active)
    n = len(idx)
    need(n >= len(words), 'too little speech for kinetic captions')
    if len(words) == 1:
        return [(start, end)]

    # Score local troughs relative to surrounding speech so quiet syllables can still win.
    db = 20 * np.log10(energy.clip(min=1e-6))
    db = np.convolve(np.pad(db, 1, mode='edge'), [0.25, 0.5, 0.25], mode='valid')
    depth = (maximum_filter1d(db, size=39) - db)[idx]
    gaps = np.r_[0, np.diff(idx) - 1, 0]
    bonus = np.r_[0, np.maximum(depth[1:], depth[:-1]).clip(0, 18) / 12, 0]
    bonus += np.where(gaps > 0, 3 + np.minimum(gaps / 24, 4), 0)
    # Strong high-frequency consonants can start well before the vowel nucleus.
    hiss = np.mean(np.abs(np.diff(chunks, axis=1)), axis=1) / energy.clip(min=0.005)
    hiss = np.convolve(np.pad(hiss, 1, mode='edge'), [0.25, 0.5, 0.25], mode='valid')
    onsets = np.flatnonzero((hiss > 0.36) & (energy > 0.004))
    fricative = np.zeros(n + 1)
    for burst in np.split(onsets, np.flatnonzero(np.diff(onsets) > 2) + 1):
        if len(burst) >= 4:
            j = int(np.searchsorted(idx, burst[0]))
            fricative[max(j - 2, 0) : j + 1] = 3.5
    weights = np.array([weight(t) for t in words])
    durations = n * weights / weights.sum()
    radius = min(120, int(1.8 * n / len(words)) + 1)
    # Keep competing paths around the expected position. The transition cost favours
    # plausible spoken durations instead of greedily reusing the same nearby silence.
    previous, cost = np.array([0]), np.array([0.0])
    trace = []
    for i, (length, target) in enumerate(zip(durations, durations.cumsum())):
        if i == len(words) - 1:
            here = np.array([n])
        else:
            here = np.arange(
                max(i + 1, int(target) - radius), min(n - len(words) + i + 1, int(target) + radius) + 1
            )
        delta = here[:, None] - previous
        # A final syllable before a pause is often held longer, even without punctuation.
        target_len = length
        if not words[i].endswith(('.', ',', '!', '?', ':', ';', '…')):
            target_len = length + (gaps[here, None] >= 20) * min(14, length * 0.35)
        scores = cost + 4.0 * (delta / target_len - 1) ** 2
        # A brief interjection can be much shorter than the following word.
        scores[delta < max(1, min(12, int(length * 0.32)))] = np.inf
        pick = scores.argmin(axis=1)
        trace.append((here, pick))
        cost = scores[np.arange(len(here)), pick] - bonus[here]
        cost += 0.32 * ((here - target) / (n / len(words))) ** 2
        if i + 1 < len(words) and words[i + 1].casefold().startswith(('s', 'x', 'ch', 'tr', 'th', 'ph')):
            cost -= fricative[here]
        if i + 1 < len(words) and words[i + 1].casefold().startswith(('c', 'k', 'qu', 't', 'p')):
            # A stop release often starts after a closure, even without preceding punctuation.
            cost -= np.minimum(gaps[here] / 6, 1.9)
        if words[i].endswith(('.', ',', '!', '?', ':', ';', '…')):
            cost -= np.minimum(gaps[here] / 30, 2)
        previous = here
    need(math.isfinite(cost[0]), 'speech too dense for word alignment')
    boundaries = []
    pos = 0
    for here, pick in reversed(trace):
        boundaries.append(int(here[pos]))
        pos = pick[pos]
    boundaries = [0, *reversed(boundaries)]
    result = []
    for a, b in itertools.pairwise(boundaries):
        lo = start if a == 0 else start + int(idx[a]) * HOP
        hi = end if b == n else start + int(idx[b - 1] + 1) * HOP
        result.append((lo, hi))
    return result


def groups(sentence):
    """Prefer a four-word read and breaks at pauses. A sentence is an absolute boundary."""
    n = len(sentence)
    if n <= 5:
        return [sentence]
    scores = [0.0] + [math.inf] * n
    path = [0] * (n + 1)
    for end in range(3, n + 1):
        for size in (3, 4, 5):
            start = end - size
            if start < 0:
                continue
            score = scores[start] + 1 + (size - 4) ** 2 * 0.18
            if start:
                before = sentence[start - 1]
                gap = sentence[start]['samples'][0] - before['samples'][1]
                score -= min(gap / (RATE * 0.25), 0.6)
                # Avoid stranding a determiner before its noun. Prefer a longer opening on ties.
                if before['text'].casefold() in {'một', 'những', 'các', 'chiếc', 'cái', 'con'}:
                    score += 0.8
                if before['text'].endswith((',', ':', ';')):
                    score -= 0.4
            if score < scores[end] - 1e-9:
                scores[end] = score
                path[end] = start
    chunks = []
    while n:
        chunks.append(sentence[path[n] : n])
        n = path[n]
    return chunks[::-1]


def timed_words(words, boundaries, span):
    """Use one clock for ASS and MP4. End a sentence before the first incomplete video frame."""
    a, b = span['samples']
    fps = Q(span['fps'])
    count = span['frames'][1] - span['frames'][0]

    def stamp(frame):
        return math.floor(frame * 100 / fps)

    def join(sample):
        return stamp(tick(Q(sample, RATE), fps))

    result = []
    for i, (lo, hi) in enumerate(boundaries):
        x, y = max(a, lo) - a, min(b, hi) - a
        if x >= y:
            continue
        # Share a frame switch inside continuous speech. Round outer limits inward.
        left = i and x > 0 and lo == boundaries[i - 1][1] and not STOP.search(words[i - 1])
        right = i + 1 < len(words) and hi < b and hi == boundaries[i + 1][0] and not STOP.search(words[i])
        start = join(x) if left else (x + 479) // 480
        stop = join(y) if right else stamp(min(count, math.floor(y * fps / RATE)))
        frames = [math.ceil(t * fps / 100) for t in (start, stop)]
        if frames[0] >= frames[1] and (lo < a or hi > b):
            continue
        need(0 <= frames[0] < frames[1] <= count and start < stop, 'word too short for this FPS')
        result.append({'text': words[i], 'samples': [x, y], 'cs': [start, stop], 'frames': frames})
    return result


def captions(cues, span, speech, speech_bounds):
    """Align whole approved fragments before intersecting the highlight. Never reflow clipped audio."""
    need(speech is not None, 'kinetic captions need an approved 48 kHz speech.wav stem')
    a, b = span['samples']
    rows = []
    previous = 0
    for cue in sorted((c for c in cues if 'text' in c), key=lambda c: c['start']):
        if cue['end'] <= a or cue['start'] >= b:
            continue
        need(cue['rate'] == RATE and 0 <= cue['start'] < cue['end'] <= len(speech), 'kinetic cue samples')
        need(cue['start'] >= previous, 'overlapping voices require phrase captions')
        previous = cue['end']
        for part in dialogue.fragments(cue):
            if part['end'] <= a or part['start'] >= b:
                continue
            lo, hi = speech_bounds(speech, part['start'], part['end'])
            if hi <= a or lo >= b:
                continue
            tokens = tokenize(part['text'])
            times = align(speech, lo, hi, tokens)
            words = timed_words(tokens, times, span)
            first = 0
            for j, word in enumerate(words, 1):
                if j < len(words) and not STOP.search(word['text']):
                    continue
                for group in groups(words[first:j]):
                    start, stop = group[0]['samples'][0], group[-1]['samples'][1]
                    rows.append(
                        {
                            'cue': cue['id'],
                            'text': ' '.join(w['text'] for w in group),
                            'samples': [start, stop],
                            'ms': [(start + 47) // 48, stop // 48],
                            'frames': [group[0]['frames'][0], group[-1]['frames'][1]],
                            'clipped': lo < a or hi > b,
                            'words': group,
                        }
                    )
                first = j
    need(rows, 'no visible spoken words in kinetic highlight')
    return rows


def timestamp(cs):
    return f'{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}'


def burn_filter(fps):
    """Give libass an unambiguous millisecond, then restore the original CFR frame clock."""
    rate = Q(fps)
    # FFmpeg may truncate 459 * (1 / 60) * 1000 to 7649, exposing a word ending at 7.65 s.
    # Sample the middle of the correct integer millisecond. Only the ASS filter sees this clock.
    return (
        f'settb=1/2000,setpts=2*floor(N*{1000 * rate.denominator}/{rate.numerator})+1,'
        'ass=filename=words.ass:fontsdir=fonts,'
        f'settb={rate.denominator}/{rate.numerator},setpts=N'
    )


def ass(rows, size, font_path):
    """An ordinary ASS event per word. Only one word is gold, including after seeking."""
    from PIL import ImageFont

    w, h = size
    center = round(h * 0.77)
    face = ImageFont.truetype(str(font_path), 48).getname()[0]
    need(not re.search(r'[,\r\n]', face), 'ASS font name')
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,{face},60,&H00F2FDFF,&H0048DDFF,&H00221305,&H00221305,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    lines = [header]

    def event(layer, start, stop, name, body):
        need(start < stop, 'empty ASS event')
        lines.append(f'Dialogue: {layer},{timestamp(start)},{timestamp(stop)},Word,{name},0,0,0,,{body}')

    for row in rows:
        text = row['text']
        tokens = [word['text'] for word in row['words']]
        for px in range(round(w * 0.074), round(w * 0.041) - 1, -1):
            font = ImageFont.truetype(str(font_path), px)
            if font.getlength(text) <= w * 0.8:
                break
        else:
            raise ValueError('kinetic text overflow, shorten the caption or use phrase mode')
        # libass uses the ascender + descender, whereas Pillow accepts the em size.
        height = sum(font.getmetrics())
        bw = round(font.getlength(text) + 0.082 * w)
        bh = height + round(0.034 * w)
        x = (w - bw) // 2
        y = center - bh // 2
        r = round(w * 0.021)
        path = (
            f'm {r} 0 l {bw - r} 0 b {bw} 0 {bw} 0 {bw} {r} l {bw} {bh - r} '
            f'b {bw} {bh} {bw} {bh} {bw - r} {bh} l {r} {bh} b 0 {bh} 0 {bh} 0 {bh - r} '
            f'l 0 {r} b 0 0 0 0 {r} 0'
        )
        plate = rf'{{\an7\pos({x},{y})\p1\1c&H221305&}}' + path
        pos = rf'{{\an5\pos({w // 2},{center})\fs{height}\b800}}'
        for i, word in enumerate(row['words']):
            begin, end = word['cs']
            if i:
                last = row['words'][i - 1]['cs'][1]
                # Preserve context through short consonant closures with no active colour.
                if 0 < begin - last < 18:
                    event(0, last, begin, 'plate', plate)
                    event(1, last, begin, 'pause', pos + text)
            colored = tokens.copy()
            colored[i] = r'{\1c&H48DDFF&}' + tokens[i] + r'{\1c&HF2FDFF&}'
            event(0, begin, end, 'plate', plate)
            event(1, begin, end, 'active', pos + ' '.join(colored))
    return '\n'.join(lines) + '\n'
