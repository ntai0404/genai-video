"""Offline cover and timed caption artwork for publish_pack. No external assets."""

import io
import os
from pathlib import Path

import numpy as np
from contracts import need, read, sha
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PAPER = (255, 253, 242)
INK = (5, 19, 34)
ACCENTS = [(255, 213, 96), (116, 251, 225), (255, 175, 144)]


def font_file():
    lock = read(HERE / 'hyperframes-lock.json')
    name = 'BeVietnamPro-ExtraBold.ttf'
    path = HERE.parent / 'runs/hyperframes' / lock['version'] / 'vendor' / name
    if path.is_file():
        need(sha(path) == lock['vendor'][name]['sha256'], 'Be Vietnam Pro hash')
        return path
    arial = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/arialbd.ttf'
    need(arial.is_file(), 'install local Be Vietnam Pro as in HyperFrames.md, or Arial Bold')
    return arial


def balance_caption(lines, font, width):
    """Keep a short two-line subtitle together at a clause boundary when it fits."""
    words = ' '.join(lines).split()
    choices = []
    for i in range(2, len(words) - 1):
        a, b = ' '.join(words[:i]), ' '.join(words[i:])
        left, right = font.getlength(a), font.getlength(b)
        if max(left, right) > width:
            continue
        boundary = a.endswith(('.', ',', '?', '!', ':', '…')) or words[i].casefold() in {
            'thì',
            'nhưng',
            'vì',
            'nếu',
            'nên',
            'một',
            'những',
            'các',
        }
        choices.append((not boundary, abs(left - right), [a, b]))
    return min(choices)[2] if choices else lines


def layout(text, font_path, size, low, width, height, max_lines, *, caption=False):
    """Fit whole words including accents. Keep explicit line breaks and reject overflow."""
    need(isinstance(text, str) and text.strip() and len(text) <= 320, 'empty or excessive artwork text')
    for px in range(size, low - 1, -2):
        font = ImageFont.truetype(str(font_path), px)
        lines = []
        for paragraph in text.splitlines():
            line = ''
            for word in paragraph.split():
                trial = (line + ' ' + word).strip()
                if line and font.getlength(trial) > width:
                    lines.append(line)
                    line = word
                else:
                    line = trial
            if line:
                lines.append(line)
        if len(lines) > max_lines:
            continue
        if caption and len(lines) == 2 and len(text.splitlines()) == 1:
            lines = balance_caption(lines, font, width)
        boxes = [font.getbbox(line) for line in lines]
        gap = max(4, round(px * 0.16))
        total = sum(y2 - y1 for _, y1, _, y2 in boxes) + gap * (len(lines) - 1)
        if total <= height and all(x2 - x1 <= width for x1, _, x2, _ in boxes):
            return font, list(zip(lines, boxes)), total, gap
    raise ValueError('text overflow, shorten the copy')


def luminance(rgb):
    x = np.asarray(rgb, dtype=np.float32) / 255
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return x @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def cover(frame, title, index, font_path, *, portrait=False, focus=0.5, zoom=1.0, kicker=''):
    """Darken behind the glyphs, then check contrast on the actual background, before drawing."""
    need(0 <= focus <= 1 and 1 <= zoom <= 3, 'cover framing')
    w, h = (720, 1280) if portrait else (1280, 720)
    sw, sh = frame.size
    scale = min(sw / w, sh / h) / zoom
    x = min(max(0, focus * sw - w * scale / 2), sw - w * scale)
    y = (sh - h * scale) / 2
    image = frame.resize((w, h), Image.Resampling.LANCZOS, (x, y, x + w * scale, y + h * scale))
    accent = ACCENTS[index % len(ACCENTS)]
    # Horizontal type sits to the left, portrait type above the subject.
    margin = 54 if portrait else 70
    tw, th = (w - 2 * margin, 228) if portrait else (564, 413)
    font, rows, total, gap = layout(title, font_path, 108 if portrait else 142, 42, tw, th, 3)
    top = (142 if kicker else 112) if portrait else (h - total) // 2 + (34 if kicker else 0)
    ink = []
    if kicker:
        small, label, _, _ = layout(kicker, font_path, 26, 18, tw - 64, 46, 1)
        ink.append((small, label[0], margin + 60, top - 59, accent))
    for i, row in enumerate(rows):
        ink.append((font, row, margin, top, accent if len(rows) > 1 and i == len(rows) - 1 else PAPER))
        top += row[1][3] - row[1][1] + gap
    boxes = []
    for f, (line, (l, t, r, b)), left, upper, color in ink:
        box = [left, upper, left + r - l, upper + b - t]
        need(
            box[0] >= 0.05 * w and box[1] >= 0.05 * h and box[2] <= 0.95 * w and box[3] <= 0.95 * h,
            'cover bounds',
        )
        boxes.append({'text': line, 'box': box, 'size': f.size, 'rgb': color})
    end = max(z['box'][3 if portrait else 2] for z in boxes)
    axis = np.arange(h if portrait else w, dtype=np.float32)
    weight = np.interp(axis, [0, end, end + (0.26 * h if portrait else 0.25 * w)], [1.0, 0.76, 0])
    if not portrait:
        weight = np.maximum(weight, np.linspace(0.94, 0, w))
    weight = np.broadcast_to(weight[:, None] if portrait else weight[None, :], (h, w))
    original = np.asarray(image, dtype=np.float32)
    for strength in (0.87, 1.02, 1.16):
        alpha = np.minimum(0.99, weight * strength).astype(np.float32)[:, :, None]
        shaded = (original * (1 - alpha) + np.asarray(INK, dtype=np.float32) * alpha).astype('uint8')
        for row in boxes:
            a, b, c, d = row['box']
            bg = float(luminance(shaded[b:d, a:c]).max())
            row['contrast'] = round(float((luminance(row['rgb']) + 0.05) / (bg + 0.05)), 3)
        if min(r['contrast'] for r in boxes) >= 4.5:
            break
    else:
        raise ValueError('cover contrast below 4.5')
    result = Image.fromarray(shaded)
    draw = ImageDraw.Draw(result)
    if kicker:
        y = (boxes[0]['box'][1] + boxes[0]['box'][3]) // 2
        draw.rectangle((margin, y - 3, margin + 42, y + 3), fill=accent)
    for f, (line, (l, t, _, _)), left, upper, color in ink:
        draw.text((left - l, upper - t), line, font=f, fill=color)
    return result, {
        'width': w,
        'height': h,
        'text': boxes,
        'minimumContrast': min(r['contrast'] for r in boxes),
    }


def overlay(size, font_path, caption, headline=''):
    """One static transparent layer per real cue. No word-by-word timing guesses."""
    w, h = size
    layer = Image.new('RGBA', size)
    draw = ImageDraw.Draw(layer)
    for label, heading in [(headline, True), (caption, False)]:
        if not label:
            continue
        font, lines, height, gap = layout(
            label,
            font_path,
            round(w * (0.098 if heading else 0.062)),
            round(w * 0.036),
            round(0.82 * w),
            round(0.17 * h),
            3,
            caption=not heading,
        )
        y = round(h * (0.182 if heading else 0.77)) - height // 2
        pad = round(0.024 * w)
        width = max(r - l for _, (l, _, r, _) in lines)
        rect = ((w - width) // 2 - pad, y - pad, (w + width) // 2 + pad, y + height + pad)
        need(
            rect[0] >= 0.05 * w and rect[1] >= 0.05 * h and rect[2] <= 0.95 * w and rect[3] <= 0.89 * h,
            'vertical type bounds',
        )
        if not heading:
            draw.rounded_rectangle(rect, radius=pad, fill=(*INK, 238))
        for line, (l, t, r, b) in lines:
            draw.text(
                ((w - r + l) // 2 - l, y - t),
                line,
                font=font,
                fill=ACCENTS[0] if heading else PAPER,
                stroke_width=round(w * 0.006) if heading else 0,
                stroke_fill=INK,
            )
            y += b - t + gap
    buffer = io.BytesIO()
    layer.save(buffer, format='PNG', compress_level=2)
    return buffer.getvalue()
