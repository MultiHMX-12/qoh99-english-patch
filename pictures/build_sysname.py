#!/usr/bin/env python3
"""Sys_name.Img: the character names in Latin letters, in the game's lettering
(HG Maru Gothic M-PRO fit from match.py/style.py). Slot k = rows 16k..16k+15, ink rows 2..13.

  build_sysname.py PNG_DIR EN_DIR   -> EN_DIR/System/Sys_name.Img.png + preview
"""
import os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
import common, match, style

NAMES = ['Saori', 'Mizuho', 'Ruriko', 'Hatsune', 'Kaede', 'Azusa', 'Chizuru', 'Mizuki', 'Akari',
         'Serika', 'Tomoko', 'Shiho', 'Aoi', 'Yuki', 'Serio', 'Multi', 'Kotone', 'Lemmy', 'Rio',
         'Ayaka', 'Rina', 'HM-12', 'Kanako', 'Tiria', 'Corin', 'Sakashita', 'Yoshie']
LAST = (31, 'Lumira')                 # the unused one at the bottom (with the dev's note above it)
SIZE, SX, SHEAR, STROKE, TRACK, CUT, R = 11.75, .75, .40, 5, 2.5, .06, 2
W, MAXW = 48, 46                      # sheet width; text + outline must fit in MAXW


GAP = 12      # supersampled px cleared between the dot of i/j and its stem (they merge otherwise)
LIFT = 5      # and the dot moved up by this much


def render(word, size, sx, shear, stroke, w, h, dx, dy):
    """match.render, with the dot of i/j kept apart from the stem"""
    SS = match.SS
    f = ImageFont.truetype(match.FONT, int(round(size * SS)))
    l, top, r, b = f.getbbox(word, stroke_width=stroke)
    big = Image.new('L', (r - l + 4 * SS + int(track_px(word) * SS), b - top + 4 * SS), 0)
    x = 2 * SS - l
    for ch in word:
        g = Image.new('L', big.size, 0)
        ImageDraw.Draw(g).text((x, 2 * SS - top), ch, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
        if ch in 'ij':
            plain = Image.new('L', big.size, 0)
            ImageDraw.Draw(plain).text((x, 2 * SS - top), ch, font=f, fill=255)
            rows = np.nonzero(np.asarray(plain).any(1))[0]
            gap = [y for y in range(rows[0], rows[-1]) if y not in set(rows)]
            dot_end, stem = gap[0], gap[-1] + 1
            a = np.asarray(g).copy()
            dot = a[:dot_end + stroke].copy(); a[:dot_end + stroke] = 0
            a[stem - stroke:stem - stroke + GAP] = 0
            a[:dot_end + stroke - LIFT] |= dot[LIFT:]
            g = Image.fromarray(a)
        big = ImageChops.lighter(big, g)
        x += f.getlength(ch) + match.TRACK * SS
    W, H = big.size
    nw = int(W * sx + shear * H) + SS
    big = big.transform((nw, H), Image.AFFINE, (1 / sx, shear / sx, -shear * H / sx, 0, 1, 0),
                        Image.BILINEAR)
    canvas = Image.new('L', (w * SS, h * SS), 0)
    canvas.paste(big, (int(round(dx * SS)), int(round(dy * SS))))
    return np.asarray(canvas.resize((w, h), Image.BOX), float) / 255


def track_px(word):
    return match.TRACK * len(word)


def draw(word, sx, track, size, dy):
    match.TRACK = track
    c = render(word, size, sx, SHEAR, STROKE, 64, 24, 0, dy)
    return style.style(c, CUT, R)


def bbox(s):
    ys, xs = np.nonzero(s)
    return ys.min(), ys.max(), xs.min(), xs.max()


def fit(word):
    """HM-12's settings; too wide -> less tracking, then narrower; descenders -> smaller"""
    size, dy = SIZE, 3 + 2           # +2: render window starts 2 rows above the slot
    for track in (TRACK, 2, 1.5, 1):
        s = draw(word, SX, track, size, dy)
        if bbox(s)[3] - bbox(s)[2] + 1 <= MAXW:
            break
    sx = SX
    while bbox(s)[3] - bbox(s)[2] + 1 > MAXW:
        sx -= .025
        s = draw(word, sx, track, size, dy)
    # align the capital's top with the game's (slot row 3 = window row 5); keep ink in rows 2..13
    while True:
        ink = s >= 10
        top = np.nonzero(ink.any(1))[0].min()
        s = np.roll(s, 5 - top, 0)
        bot = np.nonzero((s >= 10).any(1))[0].max()
        if bot <= 15 or size < 8:
            break
        size -= .25
        s = draw(word, sx, track, size, dy)
    return s, (size, sx, track)


def build(png, en):
    im = Image.open(os.path.join(png, 'System', 'Sys_name.Img.png'))
    a = np.array(im)
    hm = a[21 * 16 - 1:22 * 16 + 1].copy()          # HM-12 is already Latin: keep the game's
    a[:27 * 16] = 0
    a[LAST[0] * 16 - 1:] = 0
    for k, word in list(enumerate(NAMES)) + [LAST]:
        if word == 'HM-12':
            continue
        s, p = fit(word)
        y0, y1, x0, x1 = bbox(s)
        x = (W - (x1 - x0 + 1)) // 2 - x0
        win = s[y0:y1 + 1, :]
        for yy in range(y0, y1 + 1):
            ty = 16 * k - 2 + yy
            if 0 <= ty < a.shape[0]:
                row = s[yy, x0:x1 + 1]
                tx = x0 + x
                dst = a[ty, tx:tx + len(row)]
                m = row > 0
                # outlines of neighbours may overlap: text wins over outline
                put = m & ~((dst >= 10) & (row == 6))
                dst[put] = row[put]
        print('%2d %-10s size %.2f sx %.3f track %.1f width %d' % (k, word, p[0], p[1], p[2], x1 - x0 + 1))
    a[21 * 16:22 * 16] = hm[1:17]
    o = Image.fromarray(a, 'P'); o.putpalette(im.getpalette())
    o.info = {}
    out = os.path.join(en, 'System', 'Sys_name.Img.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    o.save(out)
    g = im.convert('RGB'); n = o.convert('RGB')
    sheet = Image.new('RGB', (W * 2 + 4, a.shape[0]), (255, 0, 255))
    sheet.paste(g, (0, 0)); sheet.paste(n, (W + 4, 0))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(common.preview('sys_name.png'))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
