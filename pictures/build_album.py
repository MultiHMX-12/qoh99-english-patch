#!/usr/bin/env python3
"""The memory album's menu words (System/title/result/omoide.Img) in English, set in Franklin
Gothic Demi in the sheet's own style (white, grey edge, black outline), and their rect table
{dx, dy, sx, sy, w, h} at 0x4a8aa8 in qoh99.exe rewritten to match.

  build_album.py PNG_DIR EN_DIR   -> EN_DIR/System/title/result/omoide.Img.png, EN_DIR/album_rects.json
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation
import common

FONT = common.font('FRADM.TTF', '05_FranklinGothicDemi.ttf')
BIG, SMALL, TINY = 15, 12, 9           # cap heights in pixels: titles, menu lines, the note
TABLE_AT = 0x4a8aa8
# original entries: (dx, dy, sx, sy, w, h); 0 title, 1-4 menu, 5 reset title, 6 question, 7-9 confirm
TABLE = [(12, 12, 0, 0, 168, 24), (16, 64, 0, 72, 112, 18), (16, 88, 0, 96, 128, 18),
         (16, 112, 0, 120, 128, 18), (16, 136, 0, 144, 112, 18), (12, 12, 0, 24, 168, 24),
         (46, 70, 0, 168, 232, 32), (98, 115, 0, 208, 128, 18), (141, 151, 128, 208, 40, 18),
         (128, 171, 168, 208, 56, 18)]
# (entry or None, lines, cap height, sheet y, centred on screen?)  the MAX HIT title (sheet 0,48,
# 168x24) is placed by code with immediates, so it keeps that rect
WORDS = [(0, ['MEMORY ALBUM'], BIG, 0, False),
         (5, ['RESET ALBUM'], BIG, 24, False),
         (None, ['MAX HIT LIST'], BIG, 48, False),
         (1, ['VIEW ALBUM'], SMALL, 72, False),
         (2, ['MAX HIT LIST'], SMALL, 96, False),
         (3, ['RESET ALBUM'], SMALL, 120, False),
         (4, ['EXIT ALBUM'], SMALL, 144, False),
         (6, ['This resets the whole album.', '(MAX HIT records are cleared too.)'], SMALL, 168, True),
         (7, ['Are you sure?'], SMALL, 200, True),
         (8, ['Yes'], SMALL, 218, True),
         (9, ['No'], SMALL, 236, True)]
TITLE_W = 200          # also patched into the MAX HIT title's code (runtime.py)
BG, EDGE = 0, 1
GREYS = {1: 8, 3: 16, 2: 32, 4: 48, 5: 64, 6: 96, 7: 128, 8: 136, 9: 152, 10: 168, 11: 184,
         12: 200, 13: 216, 14: 232, 15: 248}
SS = 4
TRACK = 1               # extra pixels between letters, so the outlines do not run together


def font_for(cap):
    """the font size whose capital H is cap pixels tall"""
    size = cap
    while True:
        f = ImageFont.truetype(FONT, size * SS)
        _, t, _, b = f.getbbox('H')
        if (b - t) / SS >= cap:
            return f
        size += 1


def coverage(text, cap):
    f = font_for(cap)
    _, t, _, _ = f.getbbox('H')
    l, _, r, b = f.getbbox(text)
    track = TRACK if text.isupper() else 0                   # capitals touch, lower case does not
    big = Image.new('L', (r - l + 2 * SS + track * SS * len(text), b - t + 2 * SS), 0)
    d, x = ImageDraw.Draw(big), -l
    for k, ch in enumerate(text):
        d.text((x, -t), ch, font=f, fill=255)
        x += f.getlength(text[:k + 1]) - f.getlength(text[:k]) + track * SS
    small = big.resize((big.width // SS, big.height // SS), Image.BOX)
    a = np.asarray(small).astype(float) / 255
    xs = np.nonzero(a.max(0) > .1)[0]
    return a[:, xs[0]:xs[-1] + 1]


def paint(cov):
    """coverage -> palette pixels: greys by coverage, a black outline one pixel round the ink"""
    ink = cov > .15
    out = np.zeros(cov.shape, np.uint8)
    out[binary_dilation(ink, structure=np.ones((3, 3)))] = EDGE
    keys = np.array(list(GREYS)); vals = np.array(list(GREYS.values()))
    idx = keys[np.abs(vals[None, :] - (cov[ink] * 248)[:, None]).argmin(1)]
    out[ink] = idx
    return out


def block(lines, cap):
    rows = []
    for k, text in enumerate(lines):
        c = coverage(text, cap if k == 0 else TINY)
        rows.append(np.pad(c, 1))
    w = max(r.shape[1] for r in rows)
    parts = []
    for r in rows:
        p = (w - r.shape[1]) // 2
        parts.append(np.pad(r, ((0, 0), (p, w - r.shape[1] - p))))
    return paint(np.vstack(parts))


RES_TABLE_AT = 0x4a8be0
# result.Img (the album's record page): the three kanji headings, rebuilt from the sheet's own
# italic alphabet (rows A-M and N-Z) and symbols; entries {dx, dy, sx, sy, w, h}
RES_TABLE = [(164, 144, 128, 0, 64, 16), (164, 168, 128, 16, 64, 16), (164, 193, 128, 32, 64, 16)]
RES_WORDS = ['PLAYS', 'USAGE', 'WIN%']
ALPHA = [(112, 128, 'ABCDEFGHIJKLM'), (129, 145, 'NOPQRSTUVWXYZ'), (96, 112, "%&'()+-*/")]
KERN = 1                # outlines of neighbouring letters overlap by this much


def letters(a):
    from scipy.ndimage import label, find_objects
    out = {}
    for y0, y1, chars in ALPHA:
        band = a[y0:y1]
        lab, n = label(band != BG, structure=np.ones((3, 3)))
        boxes = sorted(find_objects(lab), key=lambda b: b[1].start)
        for ch, b, k in zip(chars, boxes, sorted(range(1, n + 1), key=lambda k: find_objects(lab)[k - 1][1].start)):
            piece = np.where(lab[:, b[1]] == k, band[:, b[1]], BG)
            out[ch] = piece
    return out


def results(png, en):
    src = Image.open(os.path.join(png, 'System/title/result/result.Img.png'))
    a = np.array(src)
    cs = letters(a)
    table = [list(t) for t in RES_TABLE]
    for k, text in enumerate(RES_WORDS):
        dx, dy, sx, sy, w, h = RES_TABLE[k]
        a[sy:sy + h, sx:sx + w] = BG
        H = cs['A'].shape[0]
        img = np.zeros((H, 256), np.uint8)
        right = np.full(H, -99)                      # rightmost inked column so far, per row
        for c in text:
            g = cs[c]
            m = g != BG
            left = np.where(m.any(1), m.argmax(1), 99)
            x = max(0, int(max(right - left)) + 1 - KERN)   # the outlines overlap by KERN, no more
            img[:, x:x + g.shape[1]][m] = g[m]
            rr = np.where(m.any(1), x + g.shape[1] - 1 - m[:, ::-1].argmax(1), -99)
            right = np.maximum(right, rr)
        width = int(right.max()) + 1
        img = img[:, :width]
        h2 = min(H, 16)
        top = max(0, (H - 16) // 2)
        assert sx + width <= 248, text
        a[sy:sy + h2, sx:sx + width] = np.where(img[top:top + h2] != BG, img[top:top + h2], a[sy:sy + h2, sx:sx + width])
        table[k] = [dx, dy, sx, sy, width, h]
        print('%-10s %3d px' % (text, width))
    out = Image.fromarray(a, 'P'); out.putpalette(src.getpalette())
    out.save(os.path.join(en, 'System/title/result/result.Img.png'))
    out.convert('RGB').resize((512, 512), Image.NEAREST).save(common.preview('album_result.png'))
    return table


def build(png, en):
    src = Image.open(os.path.join(png, 'System/title/result/omoide.Img.png'))
    sheet = np.zeros(np.array(src).shape, np.uint8)
    table = [list(t) for t in TABLE]
    for entry, lines, cap, y, centred in WORDS:
        img = block(lines, cap)
        h, w = img.shape
        rect_h = 24 if cap == BIG else (32 if len(lines) > 1 else 18)
        top = (rect_h - h) // 2
        x0 = 1 if not centred else 0
        if cap == BIG and w + x0 > TITLE_W:
            sys.exit(f'{lines[0]}: {w} px, titles must stay within {TITLE_W}')
        assert y + rect_h <= sheet.shape[0] and w + x0 <= sheet.shape[1], lines
        sheet[y + top:y + top + h, x0:x0 + w] = np.where(img != BG, img, sheet[y + top:y + top + h, x0:x0 + w])
        rect_w = TITLE_W if cap == BIG else w + x0
        if entry is None:
            continue
        dx, dy, sx, sy, ow, oh = TABLE[entry]
        if centred:
            dx = dx + ow // 2 - rect_w // 2
        table[entry] = [dx, dy, 0, y, rect_w, rect_h]
        print('%-44s %3d px  rect %s' % (lines[0], w, table[entry]))
    out = Image.fromarray(sheet, 'P'); out.putpalette(src.getpalette())
    os.makedirs(os.path.join(en, 'System/title/result'), exist_ok=True)
    out.save(os.path.join(en, 'System/title/result/omoide.Img.png'))
    rects = json.load(open(os.path.join(en, 'rect_tables.json'))) if os.path.exists(os.path.join(en, 'rect_tables.json')) else {}
    rects[hex(TABLE_AT)] = table
    rects[hex(RES_TABLE_AT)] = results(png, en)
    json.dump(rects, open(os.path.join(en, 'rect_tables.json'), 'w'))
    out.convert('RGB').resize((512, 512), Image.NEAREST).save(common.preview('album_omoide.png'))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
