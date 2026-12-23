"""Shared dialogue timing and caption rules. All sample positions refer to the final takes."""

import re
import unicodedata

from contracts import Q, need, tick

RATE = 48000
# One vocabulary for synthesis, ASR comparison, automatic captions and explicit SRT checks.
TAGS = {
    'chuckle': ('cười nhẹ', 'cuoi nhe', 'cười khúc khích', 'cuoi khuc khich', 'chuckle', 'soft laugh', 'giggle'),
    'laugh': ('cười', 'cuoi', 'cười phá', 'cuoi pha', 'cười phá lên', 'cuoi pha len', 'cười lớn', 'cuoi lon',
              'laugh', 'laughter', 'burst out laughing', 'loud laugh', 'guffaw', '<|emotion_1|>'),
    'scoff': ('cười khẩy', 'cuoi khay', 'hừ', 'hu', 'scoff', 'snicker', 'sneer'),
    'sigh': ('thở dài', 'tho dai', 'sigh', '<|emotion_2|>'),
    'throat': ('hắng giọng', 'hang giong', 'throat', 'clear throat', 'clears throat', 'throat clearing', '<|emotion_3|>'),
    'gasp': ('giật mình', 'giat minh', 'gasp', 'startled', 'startle'),
    'sob': ('nức nở', 'nuc no', 'nghẹn', 'nghen', 'sob', 'sobbing'),
    'yawn': ('ngáp', 'ngap', 'yawn', 'yawning'),
    'cough': ('ho', 'cough', 'coughing'),
    'um': ('ngập ngừng', 'ngap ngung', 'ừm', 'um', 'uh', 'hesitate', 'hesitation'),
    'wow': ('trầm trồ', 'tram tro', 'wow', 'awe', 'amazed'),
    'pant': ('hụt hơi', 'hut hoi', 'thở gấp', 'tho gap', 'pant', 'panting', 'out of breath', 'breathless'),
}
_ALIASES = '|'.join(re.escape(name).replace(r'\ ', r'\s+') for names in TAGS.values()
                    for name in names if not name.startswith('<'))
TAG = re.compile(r'\[\s*(?:' + _ALIASES + r')\s*\]|<\s*\|\s*emotion_[^>]*>', re.I)


def clean_text(text):
    text = TAG.sub(' ', unicodedata.normalize('NFC', text))
    return re.sub(r'\s+([,.:;!?…])', r'\1', ' '.join(text.split()))


def caption_text(line):
    value = line.get('caption')
    need(value is None or isinstance(value, str), 'caption must be text')
    if value and value.strip():
        value = unicodedata.normalize('NFC', value.strip())
        need(not TAG.search(value) and not re.search(r'<\s*\|\s*emotion', value, re.I), 'technical tag in caption')
        return ' '.join(value.split())
    result = clean_text(line['text'])
    need(result and not re.search(r'<\s*\|\s*emotion', result, re.I), 'empty or unsafe caption')
    return result


def window(row):
    """Return the absolute slot start and maximum duration, in samples when given."""
    start = maximum = None
    if 'slot' in row:
        slot = row['slot']
        need(isinstance(slot, (list, tuple)) and len(slot) == 2, 'slot must be [start, end]')
        start, end = (tick(str(t), RATE) for t in slot)
        need(end > start, 'slot end must follow start')
        maximum = end - start
    if 'maxSeconds' in row:
        count = tick(str(row['maxSeconds']), RATE)
        need(count > 0, 'maxSeconds must be positive')
        maximum = min(maximum, count) if maximum is not None else count
    if 'at' in row:
        at = tick(str(row['at']), RATE)
        need(start is None or start == at, 'at conflicts with slot')
        start = at
    need('gap' not in row or start is None, 'gap conflicts with absolute timing')
    need(type(row.get('allowOverlap', False)) is bool, 'allowOverlap must be boolean')
    if 'gap' in row:
        Q(str(row['gap']))  # Validate relative timing before spending time on synthesis.
    if 'captionMaxChars' in row:
        need(
            type(row['captionMaxChars']) is int and row['captionMaxChars'] >= 8,
            'captionMaxChars must be at least 8',
        )
    return start, maximum


def position(row, length, previous, gap):
    start, maximum = window(row)
    if maximum is not None:
        need(length <= maximum, f'{row["id"]} exceeds slot by {(length - maximum) / RATE:.4f}s')
    need(Q(str(gap)) >= 0, 'default gap cannot be negative')
    delta = Q(str(row.get('gap', gap if previous else 0)))
    if start is None:
        start = previous + (1 if delta >= 0 else -1) * tick(abs(delta), RATE)
    need(start >= 0, 'negative cue start')
    need(start >= previous or row.get('allowOverlap') or delta < 0, 'take overlap ' + row['id'])
    return start, start + length


def caption_parts(text, start, wav, limit):
    """Split by words/punctuation and snap interior boundaries to quiet intervals in the take."""
    import numpy as np

    need(type(limit) is int and limit >= 8, 'captionMaxChars must be at least 8')
    words = text.split()
    parts = []
    while len(' '.join(words)) > limit:
        size = 1
        while size < len(words) and len(' '.join(words[: size + 1])) <= limit:
            size += 1
        if size == len(words):
            break
        punct = [
            i
            for i in range(1, size + 1)
            if words[i - 1][-1] in '.,!?;:…' and len(' '.join(words[:i])) >= limit * 0.4
        ]
        if punct:
            size = punct[-1]
        elif len(' '.join(words[size:])) < limit * 0.3:
            size = max(1, len(words) // 2)
        parts.append(' '.join(words[:size]))
        words = words[size:]
    parts.append(' '.join(words))
    if len(parts) == 1:
        return []
    hop = RATE // 100
    frames = np.pad(wav, (0, -len(wav) % hop)).reshape(-1, hop)
    strength = np.sqrt((frames**2).mean(axis=1))
    minimum = 45  # centiseconds
    need(len(wav) >= len(parts) * minimum * hop, 'too little time for split captions')
    weights = np.array([len(s.split()) for s in parts])
    cuts = [0]
    for i, share in enumerate(np.cumsum(weights)[:-1] / weights.sum()):
        target = len(strength) * share
        low = cuts[-1] + minimum
        high = len(wav) // hop - minimum * (len(parts) - i - 1)
        indexes = np.arange(low, high + 1)
        distance = abs(indexes - target)
        score = strength[indexes] / max(1e-9, strength.max()) + 0.002 * distance
        score += np.maximum(distance - 45, 0)
        cuts.append(int(indexes[np.argmin(score)]))
    edges = [start + c * hop for c in cuts] + [start + len(wav)]
    return [dict(start=a, end=b, text=s) for a, b, s in zip(edges, edges[1:], parts)]


def fragments(cue):
    text = caption_text(cue)
    parts = cue.get('captionParts')
    if not parts:
        return [dict(start=cue['start'], end=cue['end'], text=text)]
    cursor = cue['start']
    for part in parts:
        need(part['start'] == cursor and part['end'] > cursor and part['text'].strip(), 'caption interval')
        cursor = part['end']
    need(cursor == cue['end'] and ' '.join(p['text'] for p in parts) == text, 'stale caption parts')
    return parts


def blocks(cues):
    """Produce non-overlapping SRT blocks, stacking simultaneous speakers in script order."""
    spans = [p for c in cues if 'text' in c for p in fragments(c)]
    if all(a['end'] <= b['start'] for a, b in zip(spans, spans[1:])):
        return spans
    bounds = sorted({t for p in spans for t in (p['start'], p['end'])})
    result = []
    for a, b in zip(bounds, bounds[1:]):
        active = [p['text'] for p in spans if p['start'] <= a < p['end']]
        if active:
            result.append(dict(start=a, end=b, text='\n'.join(active)))
    return result
