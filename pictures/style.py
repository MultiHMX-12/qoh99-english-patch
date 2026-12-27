#!/usr/bin/env python3
"""Sys_name.Img lettering from a coverage render (match.py): grey levels -> palette indices,
then the dark blue outline (index 6) around the text; outside it the background (0).

  style.py WORD Y0 Y1 SIZE SX SHEAR STROKE DX DY TRACK [OUTLINE]   -> styled.png, stats
"""
import os, sys
import numpy as np
from PIL import Image
import common, match

ORDER = [(10, .96), (11, .79), (12, .70), (13, .64), (14, .58), (15, .46), (5, .15)]   # medians measured on the game's HM-12


def levels(c, cut):
    """coverage -> palette index (nearest level); below cut: no ink"""
    out = np.zeros(c.shape, np.uint8)
    vals = np.array([v for _, v in ORDER]); idx = np.array([k for k, _ in ORDER])
    ink = c >= cut
    out[ink] = idx[np.abs(c[ink, None] - vals[None]).argmin(1)]
    return out


def outline(ink, r):
    """pixels within distance r (rounded disc) of ink"""
    h, w = ink.shape; o = np.zeros_like(ink)
    ys, xs = np.nonzero(ink)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                y2, x2 = ys + dy, xs + dx
                k = (y2 >= 0) & (y2 < h) & (x2 >= 0) & (x2 < w)
                o[y2[k], x2[k]] = True
    return o


def style(c, cut=.08, r=2):
    lv = levels(c, cut)
    out = np.where(outline(lv > 0, r), 6, 0).astype(np.uint8)
    out[lv > 0] = lv[lv > 0]
    return out


if __name__ == '__main__':
    word, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    size, sx, shear, stroke, dx, dy, track = map(float, sys.argv[4:11])
    r = int(sys.argv[11]) if len(sys.argv) > 11 else 2
    match.TRACK = track
    im = Image.open(os.path.join(common.ROOT, 'work', 'png', 'System', 'Sys_name.Img.png'))
    game = np.array(im)[y0:y1]
    h, w = game.shape
    c = match.render(word, size, sx, shear, int(stroke), w, h, dx, dy)
    best = None
    for cut in (.04, .06, .08, .1, .12, .15, .2):
        s = style(c, cut, r)
        # the neighbour entries' outlines show at the window's edges: compare our rows only
        rows = slice(2, h - 2)
        same = (s[rows] == game[rows]).mean()
        ink_same = ((s[rows] > 0) == (game[rows] > 0)).mean()
        if best is None or same > best[0]:
            best = (same, ink_same, cut, s)
    same, ink_same, cut, s = best
    print('cut %.2f: %.1f%% of pixels identical, %.1f%% same shape (outline+text)' % (cut, same * 100, ink_same * 100))
    pal = im.getpalette()
    a = Image.fromarray(game, 'P'); a.putpalette(pal)
    b = Image.fromarray(s, 'P'); b.putpalette(pal)
    sheet = Image.new('RGB', (w * 2 + 4, h), (255, 0, 255))
    sheet.paste(a.convert('RGB'), (0, 0)); sheet.paste(b.convert('RGB'), (w + 4, 0))
    sheet.resize((sheet.width * 8, h * 8), Image.NEAREST).save('styled.png')
